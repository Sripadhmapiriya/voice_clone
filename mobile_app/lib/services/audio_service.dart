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
    if (Platform.isAndroid) {
      try {
        final dl = Directory('/storage/emulated/0/Download/TamilVoiceStudio');
        await dl.create(recursive: true);
        return await srcFile.copy('${dl.path}/$safe');
      } on FileSystemException {
        // Android 10 and older block direct writes here: use the app folder below.
      }
    }
    final targetDir = (Platform.isAndroid ? await getExternalStorageDirectory() : null) ??
        await getApplicationDocumentsDirectory();
    final dest = File('${targetDir.path}/$safe');
    await srcFile.copy(dest.path);
    return dest;
  }

  Future<void> dispose() async {
    await player.dispose();
  }
}
