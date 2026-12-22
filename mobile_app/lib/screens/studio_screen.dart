import 'package:flutter/material.dart';

class StudioScreen extends StatefulWidget {
  final List<Map<String, dynamic>> profiles;
  final bool generating;
  final String statusMessage;
  final bool isError;
  final Map<String, dynamic>? lastResult;
  final VoidCallback onRefreshProfiles;
  final Future<void> Function(String profileName, String text, int seed) onGenerate;
  final Future<void> Function(String filename) onPlay;
  final Future<void> Function(String filename) onSave;

  const StudioScreen({
    super.key,
    required this.profiles,
    required this.generating,
    required this.statusMessage,
    required this.isError,
    required this.lastResult,
    required this.onRefreshProfiles,
    required this.onGenerate,
    required this.onPlay,
    required this.onSave,
  });

  @override
  State<StudioScreen> createState() => _StudioScreenState();
}

class _StudioScreenState extends State<StudioScreen> {
  String? _selectedVoice;
  final _textCtrl = TextEditingController();
  final _seedCtrl = TextEditingController(text: '20261024');

  @override
  void didUpdateWidget(covariant StudioScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    final validNames = widget.profiles.map((p) => (p['profile_name'] ?? '').toString()).toSet();
    if (_selectedVoice != null && !validNames.contains(_selectedVoice)) {
      _selectedVoice = null;
    }
  }

  @override
  void dispose() {
    _textCtrl.dispose();
    _seedCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final names = widget.profiles.map((p) => (p['profile_name'] ?? '').toString()).where((n) => n.isNotEmpty).toList();
    final canGenerate = !widget.generating && _selectedVoice != null && _textCtrl.text.trim().isNotEmpty;
    final lastFile = widget.lastResult?['filename']?.toString();

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Row(
          children: [
            const Expanded(child: Text('Voiceover Studio', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold))),
            IconButton(
              onPressed: widget.generating ? null : widget.onRefreshProfiles,
              icon: const Icon(Icons.refresh),
              tooltip: 'Refresh Voices',
            ),
          ],
        ),
        const SizedBox(height: 10),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: widget.isError ? const Color(0xFF2C1519) : const Color(0xFF152238),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Text(
            widget.statusMessage,
            style: TextStyle(color: widget.isError ? const Color(0xFFFF8E99) : const Color(0xFF9CC2FF)),
          ),
        ),
        const SizedBox(height: 14),
        DropdownButtonFormField<String>(
          value: _selectedVoice,
          hint: const Text('-- Select a Voice Profile --'),
          decoration: const InputDecoration(labelText: 'Select Voice (Required)'),
          items: names.map((n) => DropdownMenuItem(value: n, child: Text(n))).toList(),
          onChanged: widget.generating ? null : (val) => setState(() => _selectedVoice = val),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: _textCtrl,
          maxLines: 6,
          onChanged: (_) => setState(() {}),
          decoration: InputDecoration(
            labelText: 'Tamil / Bilingual Script',
            hintText: 'வணக்கம் நண்பர்களே! உங்கள் தமிழ் உரையை இங்கே உள்ளிடவும்...',
            helperText: '${_textCtrl.text.length} characters',
            suffixIcon: _textCtrl.text.isEmpty
                ? null
                : IconButton(
                    icon: const Icon(Icons.clear),
                    onPressed: () => setState(() => _textCtrl.clear()),
                  ),
          ),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            SizedBox(
              width: 140,
              child: TextField(
                controller: _seedCtrl,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(labelText: 'Seed'),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: FilledButton.icon(
                onPressed: canGenerate
                    ? () => widget.onGenerate(
                          _selectedVoice!,
                          _textCtrl.text.trim(),
                          int.tryParse(_seedCtrl.text.trim()) ?? 20261024,
                        )
                    : null,
                icon: const Icon(Icons.graphic_eq),
                label: Text(widget.generating ? 'Generating...' : 'Generate Voice'),
              ),
            ),
          ],
        ),
        if (widget.generating) const Padding(padding: EdgeInsets.only(top: 12), child: LinearProgressIndicator()),
        if (lastFile != null && lastFile.isNotEmpty) ...[
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Generated: $lastFile', style: const TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  Text(
                    'Duration: ${widget.lastResult?['audio_s'] ?? '--'}s  •  Render: ${widget.lastResult?['wall_s'] ?? '--'}s',
                    style: const TextStyle(color: Color(0xFF8B949E)),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: FilledButton.icon(
                          onPressed: () => widget.onPlay(lastFile),
                          icon: const Icon(Icons.play_arrow),
                          label: const Text('Play WAV'),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () => widget.onSave(lastFile),
                          icon: const Icon(Icons.download),
                          label: const Text('Save WAV'),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }
}
