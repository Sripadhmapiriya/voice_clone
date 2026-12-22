import 'dart:io';

import 'package:audioplayers/audioplayers.dart';
import 'package:path_provider/path_provider.dart';

import 'api_client.dart';

class AudioService {
  final AudioPlayer player = AudioPlayer();
  File? currentFile;

  Future<File> cacheFileFor(String filename) async {
    final safe = ApiClient.validateWavFilename(filename);
    final dir = await getApplicationDocumentsDirectory();
    final cacheDir = Directory('${dir.path}/wav_cache');
    await cacheDir.create(recursive: true);
    return File('${cacheDir.path}/$safe');
  }

  Future<void> playFile(File file) async {
    if (!await file.exists() || await file.length() <= 44) {
      throw ApiException('WAV file is missing or invalid.');
    }
    currentFile = file;
    await player.stop();
    await player.play(DeviceFileSource(file.path));
  }

  Future<File> saveToDownloads(File srcFile, String filename) async {
    final safe = ApiClient.validateWavFilename(filename);
    Directory? targetDir;
    if (Platform.isAndroid) {
      final dl = Directory('/storage/emulated/0/Download/TamilVoiceStudio');
      try {
        await dl.create(recursive: true);
        targetDir = dl;
      } catch (_) {
        targetDir = await getExternalStorageDirectory();
      }
    }
    targetDir ??= await getApplicationDocumentsDirectory();
    final dest = File('${targetDir.path}/$safe');
    await srcFile.copy(dest.path);
    return dest;
  }

  Future<void> dispose() async {
    await player.dispose();
  }
}
