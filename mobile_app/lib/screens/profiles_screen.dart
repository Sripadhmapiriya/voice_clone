import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

class ProfilesScreen extends StatefulWidget {
  final List<Map<String, dynamic>> profiles;
  final bool busy;
  final String? statusMessage;
  final bool isError;
  final VoidCallback onRefresh;
  final Future<bool> Function(String name, String audioPath, String refText, bool consent) onCreate;
  final Future<void> Function(String oldName, String newName) onRename;
  final Future<void> Function(String name) onDelete;

  const ProfilesScreen({
    super.key,
    required this.profiles,
    required this.busy,
    required this.statusMessage,
    required this.isError,
    required this.onRefresh,
    required this.onCreate,
    required this.onRename,
    required this.onDelete,
  });

  @override
  State<ProfilesScreen> createState() => _ProfilesScreenState();
}

class _ProfilesScreenState extends State<ProfilesScreen> {
  final _nameCtrl = TextEditingController();
  final _transcriptCtrl = TextEditingController();
  String? _audioPath;
  String? _audioLabel;
  bool _consent = false;

  @override
  void dispose() {
    _nameCtrl.dispose();
    _transcriptCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickAudio() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['wav', 'mp3', 'm4a'],
    );
    if (result != null && result.files.single.path != null) {
      setState(() {
        _audioPath = result.files.single.path;
        _audioLabel = result.files.single.name;
      });
    }
  }

  Future<void> _submitAdd() async {
    if (_audioPath == null) return;
    final created = await widget.onCreate(_nameCtrl.text, _audioPath!, _transcriptCtrl.text, _consent);
    if (created && mounted) {
      setState(() {
        _nameCtrl.clear();
        _transcriptCtrl.clear();
        _audioPath = null;
        _audioLabel = null;
        _consent = false;
      });
    }
  }

  Future<void> _showRenameDialog(String oldName) async {
    final ctrl = TextEditingController(text: oldName);
    final newName = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Rename "$oldName"'),
        content: TextField(controller: ctrl, decoration: const InputDecoration(labelText: 'New Profile Name')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Rename')),
        ],
      ),
    );
    if (newName != null && newName.isNotEmpty && newName != oldName) {
      await widget.onRename(oldName, newName);
    }
  }

  Future<void> _confirmDelete(String name) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Delete "$name"?'),
        content: const Text('This permanently removes the profile and its reference audio from Google Drive.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: const Color(0xFFB3261E)),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (ok == true) {
      await widget.onDelete(name);
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Row(
          children: [
            const Expanded(child: Text('Voice Profiles', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold))),
            IconButton(onPressed: widget.busy ? null : widget.onRefresh, icon: const Icon(Icons.refresh)),
          ],
        ),
        if (widget.statusMessage != null) ...[
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: widget.isError ? const Color(0xFF2C1519) : const Color(0xFF12281D),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(widget.statusMessage!, style: TextStyle(color: widget.isError ? const Color(0xFFFF8E99) : const Color(0xFF6EE7A0))),
          ),
        ],
        if (widget.busy) const Padding(padding: EdgeInsets.only(top: 8), child: LinearProgressIndicator()),
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text('Add Voice Profile', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                const SizedBox(height: 10),
                TextField(
                  controller: _nameCtrl,
                  onChanged: (_) => setState(() {}),
                  decoration: const InputDecoration(labelText: 'Unique Profile Name'),
                ),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: widget.busy ? null : _pickAudio,
                  icon: const Icon(Icons.upload_file),
                  label: Text(_audioLabel ?? 'Select WAV, MP3, or M4A'),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _transcriptCtrl,
                  maxLines: 3,
                  onChanged: (_) => setState(() {}),
                  decoration: const InputDecoration(labelText: 'Exact Reference Transcript (Tamil)'),
                ),
                CheckboxListTile(
                  value: _consent,
                  contentPadding: EdgeInsets.zero,
                  onChanged: (v) => setState(() => _consent = v ?? false),
                  title: const Text('I confirm I have explicit permission to clone this voice.', style: TextStyle(fontSize: 13)),
                ),
                FilledButton(
                  onPressed: (widget.busy || _audioPath == null || _nameCtrl.text.trim().isEmpty || _transcriptCtrl.text.trim().isEmpty || !_consent)
                      ? null
                      : _submitAdd,
                  child: const Text('Upload & Register Profile'),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),
        const Text('Registered Voices', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
        const SizedBox(height: 8),
        ...widget.profiles.map((p) {
          final name = (p['profile_name'] ?? '').toString();
          final cloneId = (p['clone_id'] ?? '').toString();
          return Card(
            child: ListTile(
              title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600)),
              subtitle: Text('$cloneId\n${p['ref_text'] ?? ''}', maxLines: 2, overflow: TextOverflow.ellipsis),
              trailing: PopupMenuButton<String>(
                onSelected: (act) {
                  if (act == 'rename') _showRenameDialog(name);
                  if (act == 'delete') _confirmDelete(name);
                },
                itemBuilder: (_) => const [
                  PopupMenuItem(value: 'rename', child: Text('Rename')),
                  PopupMenuItem(value: 'delete', child: Text('Delete')),
                ],
              ),
            ),
          );
        }),
      ],
    );
  }
}
