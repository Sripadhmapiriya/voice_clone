import 'package:flutter/material.dart';

class SettingsScreen extends StatefulWidget {
  final String initialUrl;
  final int initialTimeout;
  final String initialKey;
  final Future<void> Function(String url, int timeoutSeconds) onSaveConfig;
  final Future<void> Function(String apiKey) onSaveKey;
  final Future<void> Function() onClearKey;
  final Future<String> Function(String url) onTestConnection;

  const SettingsScreen({
    super.key,
    required this.initialUrl,
    required this.initialTimeout,
    required this.initialKey,
    required this.onSaveConfig,
    required this.onSaveKey,
    required this.onClearKey,
    required this.onTestConnection,
  });

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late final TextEditingController _urlCtrl;
  late final TextEditingController _timeoutCtrl;
  late final TextEditingController _keyCtrl;
  bool _obscure = true;
  bool _testing = false;
  String? _banner;
  bool _isError = false;

  @override
  void initState() {
    super.initState();
    _urlCtrl = TextEditingController(text: widget.initialUrl);
    _timeoutCtrl = TextEditingController(text: widget.initialTimeout.toString());
    _keyCtrl = TextEditingController(text: widget.initialKey);
  }

  @override
  void dispose() {
    _urlCtrl.dispose();
    _timeoutCtrl.dispose();
    _keyCtrl.dispose();
    super.dispose();
  }

  void _showMsg(String msg, {bool error = false}) {
    setState(() {
      _banner = msg;
      _isError = error;
    });
  }

  Future<void> _handleSaveConfig() async {
    try {
      await widget.onSaveConfig(_urlCtrl.text, int.tryParse(_timeoutCtrl.text) ?? 180);
      _showMsg('Configuration saved.');
    } catch (e) {
      _showMsg(e.toString(), error: true);
    }
  }

  Future<void> _handleSaveKey() async {
    try {
      await widget.onSaveKey(_keyCtrl.text);
      _showMsg('API key saved securely in Android Keystore.');
    } catch (e) {
      _showMsg(e.toString(), error: true);
    }
  }

  Future<void> _handleTest() async {
    setState(() => _testing = true);
    try {
      final msg = await widget.onTestConnection(_urlCtrl.text);
      _showMsg(msg);
    } catch (e) {
      _showMsg(e.toString(), error: true);
    } finally {
      if (mounted) setState(() => _testing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('Settings', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
        const SizedBox(height: 12),
        if (_banner != null) ...[
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: _isError ? const Color(0xFF2C1519) : const Color(0xFF12281D),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(_banner!, style: TextStyle(color: _isError ? const Color(0xFFFF8E99) : const Color(0xFF6EE7A0))),
          ),
          const SizedBox(height: 12),
        ],
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text('Colab Backend Configuration', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                const SizedBox(height: 10),
                TextField(
                  controller: _urlCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Backend HTTPS URL (from Colab Section 9)',
                    hintText: 'https://your-tunnel.trycloudflare.com',
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _timeoutCtrl,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: 'Generation Timeout (seconds)'),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(child: FilledButton(onPressed: _handleSaveConfig, child: const Text('Save Configuration'))),
                    const SizedBox(width: 10),
                    Expanded(
                      child: OutlinedButton(
                        onPressed: _testing ? null : _handleTest,
                        child: Text(_testing ? 'Testing...' : 'Test Connection'),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text('API Authentication (Android Keystore)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                const SizedBox(height: 10),
                TextField(
                  controller: _keyCtrl,
                  obscureText: _obscure,
                  decoration: InputDecoration(
                    labelText: 'Session API Key (from Colab Section 9)',
                    suffixIcon: IconButton(
                      icon: Icon(_obscure ? Icons.visibility : Icons.visibility_off),
                      onPressed: () => setState(() => _obscure = !_obscure),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(child: FilledButton(onPressed: _handleSaveKey, child: const Text('Save API Key'))),
                    const SizedBox(width: 10),
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () async {
                          await widget.onClearKey();
                          _keyCtrl.clear();
                          _showMsg('Stored API key cleared.');
                        },
                        child: const Text('Clear Key'),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
