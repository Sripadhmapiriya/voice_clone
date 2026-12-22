import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

class AppSettings {
  final String backendUrl;
  final int timeoutSeconds;

  const AppSettings({
    this.backendUrl = '',
    this.timeoutSeconds = 180,
  });
}

class StorageService {
  static const _urlKey = 'backend_url';
  static const _timeoutKey = 'request_timeout_s';
  static const _apiKeyStorageKey = 'colab_session_api_key';

  final FlutterSecureStorage _secure = const FlutterSecureStorage(
    aOptions: AndroidOptions(encryptedSharedPreferences: true),
  );

  static String normalizeBackendUrl(String raw) {
    final cleaned = raw.trim().replaceAll(RegExp(r'/+$'), '');
    if (cleaned.isEmpty) return '';
    final uri = Uri.tryParse(cleaned);
    if (uri == null || !uri.hasScheme || uri.host.isEmpty) {
      throw const FormatException('Backend URL must be a valid https:// URL.');
    }
    if (uri.scheme != 'https' && uri.host != '127.0.0.1' && uri.host != 'localhost') {
      throw const FormatException('Remote backend URLs must use https://.');
    }
    if (uri.host.toLowerCase().endsWith('.internal')) {
      throw const FormatException('Internal Colab runtime URLs (*.internal) are not reachable.');
    }
    return cleaned;
  }

  Future<AppSettings> loadSettings() async {
    final prefs = await SharedPreferences.getInstance();
    return AppSettings(
      backendUrl: prefs.getString(_urlKey) ?? '',
      timeoutSeconds: prefs.getInt(_timeoutKey) ?? 180,
    );
  }

  Future<void> saveSettings(AppSettings settings) async {
    final prefs = await SharedPreferences.getInstance();
    final normalized = normalizeBackendUrl(settings.backendUrl);
    await prefs.setString(_urlKey, normalized);
    await prefs.setInt(_timeoutKey, settings.timeoutSeconds.clamp(30, 600));
  }

  Future<String?> getApiKey() async {
    final val = await _secure.read(key: _apiKeyStorageKey);
    final trimmed = val?.trim() ?? '';
    return trimmed.isEmpty ? null : trimmed;
  }

  Future<void> saveApiKey(String apiKey) async {
    final cleaned = apiKey.trim();
    if (cleaned.isEmpty) {
      throw const FormatException('API key cannot be empty.');
    }
    if (cleaned == _apiKeyStorageKey) {
      throw const FormatException('Enter the actual Session API Key from Colab, not the label.');
    }
    await _secure.write(key: _apiKeyStorageKey, value: cleaned);
  }

  Future<void> deleteApiKey() async {
    await _secure.delete(key: _apiKeyStorageKey);
  }
}
