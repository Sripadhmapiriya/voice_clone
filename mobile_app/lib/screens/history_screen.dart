import 'package:flutter/material.dart';

class HistoryScreen extends StatelessWidget {
  final List<Map<String, dynamic>> history;
  final bool loading;
  final VoidCallback onRefresh;
  final Future<void> Function(String filename) onPlay;
  final Future<void> Function(String filename) onSave;

  const HistoryScreen({
    super.key,
    required this.history,
    required this.loading,
    required this.onRefresh,
    required this.onPlay,
    required this.onSave,
  });

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      onRefresh: () async => onRefresh(),
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Row(
            children: [
              const Expanded(child: Text('Generation History', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold))),
              IconButton(onPressed: loading ? null : onRefresh, icon: const Icon(Icons.refresh)),
            ],
          ),
          if (loading) const LinearProgressIndicator(),
          const SizedBox(height: 10),
          if (history.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(16),
                child: Text('No generation history found.', style: TextStyle(color: Color(0xFF8B949E))),
              ),
            )
          else
            ...history.map((item) {
              final fname = (item['filename'] ?? '').toString();
              final avail = item['audio_available'] == true && fname.isNotEmpty;
              return Card(
                child: ListTile(
                  title: Text('${item['profile_name'] ?? ''}  •  ${item['timestamp'] ?? ''}'),
                  subtitle: Text(
                    '${item['text'] ?? ''}\nFile: $fname (${avail ? 'Available' : 'Unavailable'})',
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                  ),
                  trailing: avail
                      ? Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            IconButton(icon: const Icon(Icons.play_arrow), onPressed: () => onPlay(fname)),
                            IconButton(icon: const Icon(Icons.download), onPressed: () => onSave(fname)),
                          ],
                        )
                      : const Icon(Icons.error_outline, color: Color(0xFF8B949E)),
                ),
              );
            }),
        ],
      ),
    );
  }
}
