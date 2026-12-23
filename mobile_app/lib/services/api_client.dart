import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final String message;
  final int? statusCode;

  ApiException(this.message, {this.statusCode});

  @override
  String toString() => message;
}

class ApiClient {
  final String baseUrl;
  final String apiKey;
  final Duration timeout;

  ApiClient({
    required String baseUrl,
    required this.apiKey,
    int timeoutSeconds = 180,
  })  : baseUrl = baseUrl.trim().replaceAll(RegExp(r'/+$'), ''),
        timeout = Duration(seconds: timeoutSeconds);

  Map<String, String> _headers({bool jsonBody = false}) {
    if (apiKey.trim().isEmpty) {
      throw ApiException('Session API Key is missing. Configure it in Settings.');
    }
    return {
      'Authorization': 'Bearer ${apiKey.trim()}',
      if (jsonBody) 'Content-Type': 'application/json',
    };
  }

  Uri _uri(String path, [Map<String, String>? query]) {
    if (baseUrl.isEmpty) {
      throw ApiException('Backend URL is not configured. Configure it in Settings.');
    }
    return Uri.parse('$baseUrl$path').replace(queryParameters: query);
  }

  static String validateWavFilename(String filename) {
    final clean = filename.trim();
    if (clean.isEmpty ||
        clean.contains('/') ||
        clean.contains('\\') ||
        clean.contains('..') ||
        !RegExp(r'^[A-Za-z0-9._-]+\.wav$').hasMatch(clean)) {
      throw ApiException('Invalid WAV filename.');
    }
    return clean;
  }

  Map<String, dynamic> _handleJson(http.Response resp) {
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      final decoded = jsonDecode(utf8.decode(resp.bodyBytes));
      if (decoded is Map<String, dynamic>) return decoded;
      throw ApiException('Unexpected JSON response from backend.');
    }
    String detail = '';
    try {
      final decoded = jsonDecode(utf8.decode(resp.bodyBytes));
      if (decoded is Map<String, dynamic> && decoded['detail'] != null) {
        detail = decoded['detail'].toString();
      }
    } catch (_) {}

    if (resp.statusCode == 401 || resp.statusCode == 403) {
      throw ApiException('Authentication failed: ${detail.isNotEmpty ? detail : 'Invalid API key.'}', statusCode: resp.statusCode);
    }
    if (resp.statusCode == 502 || resp.statusCode == 504 || resp.statusCode == 530) {
      throw ApiException(
        'Colab Cloudflare tunnel is unreachable or expired (HTTP ${resp.statusCode}). Re-run Colab and update Settings.',
        statusCode: resp.statusCode,
      );
    }
    if (resp.statusCode == 524) {
      throw ApiException(
        'Cloudflare stopped waiting, but Colab may still be working. Refresh in a minute, or use a shorter script.',
        statusCode: resp.statusCode,
      );
    }
    throw ApiException(detail.isNotEmpty ? detail : 'HTTP ${resp.statusCode}', statusCode: resp.statusCode);
  }

  Future<T> _wrapNetwork<T>(Future<T> Function() fn) async {
    try {
      return await fn();
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw ApiException('Request timed out waiting for the Colab T4 backend.');
    } on SocketException {
      throw ApiException('Could not reach Colab backend. Check internet and tunnel URL.');
    } catch (e) {
      throw ApiException('Network error: $e');
    }
  }

  Future<Map<String, dynamic>> health() => _wrapNetwork(() async {
        final resp = await http.get(_uri('/api/health'), headers: _headers()).timeout(const Duration(seconds: 15));
        return _handleJson(resp);
      });

  Future<List<Map<String, dynamic>>> listProfiles({bool refresh = false}) => _wrapNetwork(() async {
        final resp = await http
            .get(_uri('/api/profiles', refresh ? {'refresh': 'true'} : null), headers: _headers())
            .timeout(const Duration(seconds: 20));
        final data = _handleJson(resp);
        return (data['profiles'] as List? ?? []).cast<Map<String, dynamic>>();
      });

  Future<Map<String, dynamic>> createProfile({
    required String profileName,
    required String audioPath,
    required String refText,
    required bool consent,
  }) =>
      _wrapNetwork(() async {
        final req = http.MultipartRequest('POST', _uri('/api/profiles'))
          ..headers.addAll(_headers())
          ..fields['profile_name'] = profileName.trim()
          ..fields['ref_text'] = refText.trim()
          ..fields['consent'] = consent ? 'true' : 'false'
          ..files.add(await http.MultipartFile.fromPath('audio_file', audioPath));
        final streamed = await req.send().timeout(timeout);
        final resp = await http.Response.fromStream(streamed).timeout(timeout);
        return _handleJson(resp);
      });

  Future<Map<String, dynamic>> renameProfile(String oldName, String newName) => _wrapNetwork(() async {
        final resp = await http
            .patch(
              _uri('/api/profiles/${Uri.encodeComponent(oldName)}'),
              headers: _headers(jsonBody: true),
              body: jsonEncode({'new_name': newName.trim()}),
            )
            .timeout(const Duration(seconds: 20));
        return _handleJson(resp);
      });

  Future<void> deleteProfile(String profileName) => _wrapNetwork(() async {
        final resp = await http
            .delete(_uri('/api/profiles/${Uri.encodeComponent(profileName)}'), headers: _headers())
            .timeout(const Duration(seconds: 20));
        _handleJson(resp);
      });

  Future<Map<String, dynamic>> generateSpeech({
    required String profileName,
    required String text,
    int seed = 20261024,
  }) =>
      _wrapNetwork(() async {
        final resp = await http
            .post(
              _uri('/api/generate'),
              headers: _headers(jsonBody: true),
              body: jsonEncode({
                'profile_name': profileName.trim(),
                'text': text.trim(),
                'seed': seed,
              }),
            )
            .timeout(timeout);
        return _handleJson(resp);
      });

  Future<List<Map<String, dynamic>>> listHistory() => _wrapNetwork(() async {
        final resp = await http.get(_uri('/api/history'), headers: _headers()).timeout(const Duration(seconds: 20));
        final data = _handleJson(resp);
        return (data['history'] as List? ?? []).cast<Map<String, dynamic>>();
      });

  Future<File> downloadWav(String filename, File destFile, {bool fromHistory = false}) => _wrapNetwork(() async {
        final safe = validateWavFilename(filename);
        final path = fromHistory ? '/api/history/$safe' : '/api/audio/$safe';
        final resp = await http.get(_uri(path), headers: _headers()).timeout(const Duration(seconds: 60));
        if (resp.statusCode >= 400) {
          _handleJson(resp);
        }
        final bytes = resp.bodyBytes;
        if (bytes.length <= 44 || String.fromCharCodes(bytes.take(4)) != 'RIFF') {
          throw ApiException('Backend returned an invalid WAV file.');
        }
        await destFile.parent.create(recursive: true);
        await destFile.writeAsBytes(bytes, flush: true);
        return destFile;
      });
}
