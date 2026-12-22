import 'package:flutter/material.dart';

class DashboardScreen extends StatelessWidget {
  final bool loading;
  final bool connected;
  final String statusMessage;
  final Map<String, dynamic>? health;
  final int profileCount;
  final List<Map<String, dynamic>> history;
  final VoidCallback onRefresh;
  final VoidCallback onOpenStudio;

  const DashboardScreen({
    super.key,
    required this.loading,
    required this.connected,
    required this.statusMessage,
    required this.health,
    required this.profileCount,
    required this.history,
    required this.onRefresh,
    required this.onOpenStudio,
  });

  @override
  Widget build(BuildContext context) {
    final gpu = health?['gpu_name']?.toString() ?? '--';
    final modelReady = health?['model_ready'] == true;
    final vramAlloc = health?['vram_allocated_gb'];
    final vramTotal = health?['vram_total_gb'];
    final vramText = (vramAlloc != null && vramTotal != null) ? '$vramAlloc / $vramTotal GB' : '--';

    return RefreshIndicator(
      onRefresh: () async => onRefresh(),
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Row(
            children: [
              const Expanded(
                child: Text('Dashboard', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
              ),
              IconButton(
                onPressed: loading ? null : onRefresh,
                icon: const Icon(Icons.refresh),
                tooltip: 'Refresh Status',
              ),
              const SizedBox(width: 4),
              FilledButton(
                onPressed: onOpenStudio,
                child: const Text('Studio'),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: connected ? const Color(0xFF12281D) : const Color(0xFF2B2210),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(
                color: connected ? const Color(0xFF235339) : const Color(0xFF5D4719),
              ),
            ),
            child: Text(
              loading ? 'Checking Colab backend...' : statusMessage,
              style: TextStyle(
                color: connected ? const Color(0xFF6EE7A0) : const Color(0xFFF2C96B),
              ),
            ),
          ),
          const SizedBox(height: 14),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 10,
            mainAxisSpacing: 10,
            childAspectRatio: 1.75,
            children: [
              _metricCard('CONNECTION', connected ? 'Connected' : 'Offline'),
              _metricCard('MAYA 2 MODEL', connected ? (modelReady ? 'Ready' : 'Not Ready') : 'Unavailable'),
              _metricCard('GPU / VRAM', connected ? '$gpu\n$vramText' : '--'),
              _metricCard('VOICES', connected ? '$profileCount' : '--'),
            ],
          ),
          if (!connected) ...[
            const SizedBox(height: 14),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: const [
                    Text(
                      'Colab Session Expired or Limit Reached?',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                    ),
                    SizedBox(height: 8),
                    Text(
                      '1. Open Freelance_Factory_Colab_Backend.ipynb in Google Colab (T4 GPU).\n'
                      '2. If Colab disconnected: run Section 1 -> Runtime > Restart session -> Sections 2-9.\n'
                      '   (If VM is still alive: run Sections 7-9.)\n'
                      '3. Copy the new Tunnel URL and Owner API Key from Section 9.\n'
                      '4. Open Settings -> Save Configuration -> Save API Key -> Test Connection.',
                      style: TextStyle(color: Color(0xFF9BA7B4), height: 1.4),
                    ),
                  ],
                ),
              ),
            ),
          ],
          const SizedBox(height: 14),
          const Text('Recent Generation History', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          const SizedBox(height: 8),
          if (history.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(16),
                child: Text('No recent generations loaded.', style: TextStyle(color: Color(0xFF8B949E))),
              ),
            )
          else
            ...history.take(5).map((item) => Card(
                  child: ListTile(
                    title: Text('${item['profile_name'] ?? ''}  •  ${item['filename'] ?? ''}'),
                    subtitle: Text(
                      (item['text'] ?? '').toString(),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                )),
        ],
      ),
    );
  }

  Widget _metricCard(String label, String value) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(label, style: const TextStyle(fontSize: 11, color: Color(0xFF8B949E), fontWeight: FontWeight.w600)),
            const SizedBox(height: 4),
            Text(value, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold), maxLines: 2, overflow: TextOverflow.ellipsis),
          ],
        ),
      ),
    );
  }
}
