import 'package:flutter/material.dart';

import 'screens/dashboard_screen.dart';
import 'screens/history_screen.dart';
import 'screens/profiles_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/studio_screen.dart';
import 'services/api_client.dart';
import 'services/audio_service.dart';
import 'services/storage_service.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const TamilVoiceStudioApp());
}

class TamilVoiceStudioApp extends StatelessWidget {
  const TamilVoiceStudioApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Freelance Factory – Tamil Voice Studio',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF0D1117),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF4F7DF3),
          secondary: Color(0xFF7C5CFF),
          surface: Color(0xFF161D28),
        ),
        cardTheme: CardThemeData(
          color: const Color(0xFF161D28),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(10),
            side: const BorderSide(color: Color(0xFF253042)),
          ),
        ),
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: const Color(0xFF0F151E),
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
        ),
      ),
      home: const MainShell(),
    );
  }
}

class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  final StorageService _storage = StorageService();
  final AudioService _audio = AudioService();

  int _tabIndex = 0;
  AppSettings _settings = const AppSettings();
  String? _apiKey;
  bool _initialized = false;

  bool _dashLoading = false;
  bool _connected = false;
  String _dashMessage = 'Configure Settings to connect to your Colab T4 backend.';
  Map<String, dynamic>? _health;
  List<Map<String, dynamic>> _profiles = [];
  List<Map<String, dynamic>> _history = [];

  bool _profilesBusy = false;
  String? _profileMsg;
  bool _profileErr = false;

  bool _generating = false;
  String _studioMsg = 'Select a voice profile and enter Tamil text to generate.';
  bool _studioErr = false;
  Map<String, dynamic>? _lastGen;

  bool _historyLoading = false;

  @override
  void initState() {
    super.initState();
    _initApp();
  }

  @override
  void dispose() {
    _audio.dispose();
    super.dispose();
  }

  Future<void> _initApp() async {
    final settings = await _storage.loadSettings();
    String? key;
    try {
      key = await _storage.getApiKey();
    } catch (_) {
      // Unreadable stored key: start without it so the user can paste a new one.
      key = null;
    }
    if (!mounted) return;
    setState(() {
      _settings = settings;
      _apiKey = key;
      _initialized = true;
    });
    if (settings.backendUrl.isNotEmpty && (key ?? '').isNotEmpty) {
      await _refreshAll();
    }
  }

  ApiClient _client({String? urlOverride}) {
    return ApiClient(
      baseUrl: urlOverride ?? _settings.backendUrl,
      apiKey: _apiKey ?? '',
      timeoutSeconds: _settings.timeoutSeconds,
    );
  }

  Future<void> _refreshAll() async {
    setState(() => _dashLoading = true);
    try {
      final c = _client();
      final h = await c.health();
      final p = await c.listProfiles();
      final hist = await c.listHistory();
      if (!mounted) return;
      setState(() {
        _connected = true;
        _health = h;
        _profiles = p;
        _history = hist;
        _dashMessage = 'Connected to ${h['gpu_name'] ?? 'Colab T4'}';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _connected = false;
        _dashMessage = e.toString();
      });
    } finally {
      if (mounted) setState(() => _dashLoading = false);
    }
  }

  Future<void> _playFilename(String filename, {bool fromHistory = false}) async {
    try {
      final cacheFile = await _audio.cacheFileFor(filename);
      if (!await cacheFile.exists()) {
        await _client().downloadWav(filename, cacheFile, fromHistory: fromHistory);
      }
      await _audio.playFile(cacheFile);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Playing $filename')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Playback error: $e')));
      }
    }
  }

  Future<void> _saveFilename(String filename, {bool fromHistory = false}) async {
    try {
      final cacheFile = await _audio.cacheFileFor(filename);
      if (!await cacheFile.exists()) {
        await _client().downloadWav(filename, cacheFile, fromHistory: fromHistory);
      }
      final saved = await _audio.saveToDownloads(cacheFile, filename);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Saved to ${saved.path}')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Save failed: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_initialized) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    final screens = [
      DashboardScreen(
        loading: _dashLoading,
        connected: _connected,
        statusMessage: _dashMessage,
        health: _health,
        profileCount: _profiles.length,
        history: _history,
        onRefresh: _refreshAll,
        onOpenStudio: () => setState(() => _tabIndex = 2),
      ),
      ProfilesScreen(
        profiles: _profiles,
        busy: _profilesBusy,
        statusMessage: _profileMsg,
        isError: _profileErr,
        onRefresh: () async {
          setState(() => _profilesBusy = true);
          try {
            final list = await _client().listProfiles(refresh: true);
            setState(() {
              _profiles = list;
              _profileMsg = 'Loaded ${list.length} profile(s).';
              _profileErr = false;
            });
          } catch (e) {
            setState(() {
              _profileMsg = e.toString();
              _profileErr = true;
            });
          } finally {
            setState(() => _profilesBusy = false);
          }
        },
        onCreate: (name, path, text, consent) async {
          setState(() => _profilesBusy = true);
          try {
            await _client().createProfile(profileName: name, audioPath: path, refText: text, consent: consent);
            final list = await _client().listProfiles();
            setState(() {
              _profiles = list;
              _profileMsg = 'Registered "$name".';
              _profileErr = false;
            });
            return true;
          } catch (e) {
            setState(() {
              _profileMsg = e.toString();
              _profileErr = true;
            });
            return false;
          } finally {
            setState(() => _profilesBusy = false);
          }
        },
        onRename: (oldName, newName) async {
          setState(() => _profilesBusy = true);
          try {
            await _client().renameProfile(oldName, newName);
            final list = await _client().listProfiles();
            setState(() {
              _profiles = list;
              _profileMsg = 'Renamed "$oldName" to "$newName".';
              _profileErr = false;
            });
          } catch (e) {
            setState(() {
              _profileMsg = e.toString();
              _profileErr = true;
            });
          } finally {
            setState(() => _profilesBusy = false);
          }
        },
        onDelete: (name) async {
          setState(() => _profilesBusy = true);
          try {
            await _client().deleteProfile(name);
            final list = await _client().listProfiles();
            setState(() {
              _profiles = list;
              _profileMsg = 'Deleted "$name".';
              _profileErr = false;
            });
          } catch (e) {
            setState(() {
              _profileMsg = e.toString();
              _profileErr = true;
            });
          } finally {
            setState(() => _profilesBusy = false);
          }
        },
      ),
      StudioScreen(
        profiles: _profiles,
        generating: _generating,
        statusMessage: _studioMsg,
        isError: _studioErr,
        lastResult: _lastGen,
        onRefreshProfiles: () async {
          try {
            final list = await _client().listProfiles(refresh: true);
            setState(() => _profiles = list);
          } catch (e) {
            setState(() {
              _studioMsg = e.toString();
              _studioErr = true;
            });
          }
        },
        onGenerate: (profileName, text, seed) async {
          setState(() {
            _generating = true;
            _studioMsg = 'Synthesizing Tamil speech with "$profileName"...';
            _studioErr = false;
          });
          try {
            final res = await _client().generateSpeech(profileName: profileName, text: text, seed: seed);
            final fname = (res['filename'] ?? '').toString();
            if (fname.isNotEmpty) {
              final cacheFile = await _audio.cacheFileFor(fname);
              await _client().downloadWav(fname, cacheFile);
            }
            final hist = await _client().listHistory();
            setState(() {
              _lastGen = res;
              _history = hist;
              _studioMsg = 'Generated $fname (${res['audio_s']}s).';
              _studioErr = false;
            });
          } catch (e) {
            setState(() {
              _studioMsg = e.toString();
              _studioErr = true;
            });
          } finally {
            setState(() => _generating = false);
          }
        },
        onPlay: (fn) => _playFilename(fn),
        onSave: (fn) => _saveFilename(fn),
      ),
      HistoryScreen(
        history: _history,
        loading: _historyLoading,
        onRefresh: () async {
          setState(() => _historyLoading = true);
          try {
            final hist = await _client().listHistory();
            setState(() => _history = hist);
          } catch (e) {
            if (context.mounted) {
              ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('History refresh failed: $e')));
            }
          } finally {
            setState(() => _historyLoading = false);
          }
        },
        onPlay: (fn) => _playFilename(fn, fromHistory: true),
        onSave: (fn) => _saveFilename(fn, fromHistory: true),
      ),
      SettingsScreen(
        initialUrl: _settings.backendUrl,
        initialTimeout: _settings.timeoutSeconds,
        initialKey: _apiKey ?? '',
        onSaveConfig: (url, timeout) async {
          final updated = AppSettings(backendUrl: url, timeoutSeconds: timeout);
          await _storage.saveSettings(updated);
          _settings = await _storage.loadSettings();
          await _refreshAll();
        },
        onSaveKey: (key) async {
          await _storage.saveApiKey(key);
          _apiKey = await _storage.getApiKey();
          await _refreshAll();
        },
        onClearKey: () async {
          await _storage.deleteApiKey();
          _apiKey = null;
          setState(() => _connected = false);
        },
        onTestConnection: (url) async {
          final h = await _client(urlOverride: url).health();
          return 'Connected! GPU: ${h['gpu_name']} | Model Ready: ${h['model_ready']}';
        },
      ),
    ];

    return Scaffold(
      appBar: AppBar(title: const Text('Freelance Factory – Tamil Voice Studio')),
      body: IndexedStack(index: _tabIndex, children: screens),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), label: 'Dashboard'),
          NavigationDestination(icon: Icon(Icons.record_voice_over_outlined), label: 'Profiles'),
          NavigationDestination(icon: Icon(Icons.mic_none), label: 'Studio'),
          NavigationDestination(icon: Icon(Icons.history), label: 'History'),
          NavigationDestination(icon: Icon(Icons.settings_outlined), label: 'Settings'),
        ],
      ),
    );
  }
}
