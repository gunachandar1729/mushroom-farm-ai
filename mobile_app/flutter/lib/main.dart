import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

const apiBaseUrl = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000',
);

void main() => runApp(const MycoFieldApp());

class MycoFieldApp extends StatelessWidget {
  const MycoFieldApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'MycoField',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xff101512),
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xffd9f178),
          brightness: Brightness.dark,
        ),
        cardTheme: CardThemeData(
          color: const Color(0xff171e19),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
            side: const BorderSide(color: Color(0xff2a342c)),
          ),
        ),
      ),
      home: const DashboardScreen(),
    );
  }
}

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int tab = 0;
  bool loading = true;
  bool asking = false;
  String? error;
  String? agentReply;
  Map<String, dynamic> live = {};
  Map<String, dynamic> growth = {};
  List<dynamic> alerts = [];

  @override
  void initState() {
    super.initState();
    loadData();
  }

  Future<dynamic> request(String path) async {
    final response = await http.get(Uri.parse('$apiBaseUrl$path'));
    final decoded = jsonDecode(response.body);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw Exception(decoded['error'] ?? 'The API returned an error.');
    }
    return decoded;
  }

  Future<dynamic> post(String path, Map<String, dynamic> payload) async {
    final response = await http.post(
      Uri.parse('$apiBaseUrl$path'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(payload),
    );
    final decoded = jsonDecode(response.body);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw Exception(decoded['detail'] ?? decoded['error'] ?? 'The API returned an error.');
    }
    return decoded;
  }

  Future<void> loadData() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final results = await Future.wait([
        request('/api/v1/dashboard/live'),
        request('/api/v1/alerts'),
        request('/api/v1/dashboard/growth-analysis'),
      ]);
      setState(() {
        live = Map<String, dynamic>.from(results[0] as Map);
        alerts = List<dynamic>.from((results[1] as Map)['alerts'] ?? []);
        growth = Map<String, dynamic>.from(results[2] as Map);
        loading = false;
      });
    } catch (exception) {
      setState(() {
        error = '$exception\nCheck API_BASE_URL: $apiBaseUrl';
        loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      _homePage(),
      _cameraPage(),
      _growthPage(),
      _alertsPage(),
      _aiPage(),
    ];
    return Scaffold(
      appBar: AppBar(
        title: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('MycoField', style: TextStyle(fontWeight: FontWeight.bold)),
            Text('MUSHROOM FARM INTELLIGENCE',
                style: TextStyle(fontSize: 10, letterSpacing: 1.1)),
          ],
        ),
        actions: [
          IconButton(onPressed: loadData, icon: const Icon(Icons.refresh)),
        ],
      ),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: loadData,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  if (error != null) _errorBanner(),
                  pages[tab],
                ],
              ),
            ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (index) => setState(() => tab = index),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.videocam), label: 'Camera'),
          NavigationDestination(icon: Icon(Icons.show_chart), label: 'Growth'),
          NavigationDestination(icon: Icon(Icons.warning_amber), label: 'Alerts'),
          NavigationDestination(icon: Icon(Icons.auto_awesome), label: 'AI'),
        ],
      ),
    );
  }

  Widget _errorBanner() => Card(
        child: Text(error!, style: const TextStyle(color: Color(0xfff19d68))),
      );

  Widget _card(String title, Widget child) => Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title,
                  style: const TextStyle(
                      color: Color(0xff84d1bb),
                      fontSize: 11,
                      letterSpacing: 1.1)),
              const SizedBox(height: 10),
              child,
            ],
          ),
        ),
      );

  Widget _homePage() {
    final sensor = live['sensor'] as Map<String, dynamic>?;
    final observation = live['observation'] as Map<String, dynamic>?;
    return Column(children: [
      _card(
        'FARM STATUS',
        Text(observation?['timestamp'] == null
            ? 'Camera frame unavailable'
            : 'MycoField is monitoring\nLatest capture: ${observation!['timestamp']}',
            style: const TextStyle(fontSize: 17)),
      ),
      Row(children: [
        Expanded(child: _metric('TEMPERATURE', sensor?['temperature'], '°C')),
        const SizedBox(width: 10),
        Expanded(child: _metric('HUMIDITY', sensor?['humidity'], '%')),
      ]),
      _card('OPEN ALERTS', Text('${alerts.length} active alerts',
          style: const TextStyle(fontSize: 22, color: Color(0xffd9f178)))),
    ]);
  }

  Widget _metric(String label, dynamic value, String unit) => Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(label, style: const TextStyle(color: Color(0xff819087), fontSize: 11)),
            const SizedBox(height: 8),
            Text('${value ?? '--'} $unit',
                style: const TextStyle(
                    color: Color(0xffd9f178),
                    fontSize: 21,
                    fontWeight: FontWeight.bold)),
          ]),
        ),
      );

  Widget _cameraPage() {
    final observation = live['observation'] as Map<String, dynamic>?;
    final imageUrl = observation?['image_url'] as String?;
    return Column(children: [
      _card('ESP32-CAM CONNECTION', Text(
          imageUrl == null ? 'UNAVAILABLE' : 'CONNECTED',
          style: TextStyle(
              color: imageUrl == null
                  ? const Color(0xfff19d68)
                  : const Color(0xffd9f178),
              fontWeight: FontWeight.bold))),
      _card(
        'LATEST CAMERA FRAME',
        imageUrl == null
            ? const SizedBox(height: 180, child: Center(child: Text('No camera image available')))
            : ClipRRect(
                borderRadius: BorderRadius.circular(9),
                child: Image.network(imageUrl, height: 220, width: double.infinity, fit: BoxFit.cover),
              ),
      ),
    ]);
  }

  Widget _growthPage() => _card(
        'GROWTH INTELLIGENCE',
        growth['error'] != null
            ? Text(growth['error'].toString())
            : Text(
                'Measurements: ${(growth['analysis'] as Map?)?['measurements']?.length ?? 0}\n'
                '${(growth['analysis'] as Map?)?['guidance'] ?? 'No growth guidance is available yet.'}\n\n'
                'Physical centimetre values require a visible calibration marker.',
              ),
      );

  Widget _alertsPage() => alerts.isEmpty
      ? _card('ALERTS', const Text('No alerts have been recorded.'))
      : Column(
          children: alerts.map((item) {
            final alert = Map<String, dynamic>.from(item as Map);
            return _card(alert['title'] ?? 'Farm alert',
                Text(alert['message'] ?? 'Details unavailable'));
          }).toList(),
        );

  Widget _aiPage() {
    const questions = [
      'How is my farm?',
      'What is the current environment?',
      'Are there any alerts?',
      'Is contamination detected?',
      'How is growth changing?',
      'What is the camera status?',
    ];
    return Column(
      children: [
        _card(
          'GROUNDED AI ASSISTANT',
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Answers are generated from the latest Supabase-backed farm data. '
                'Missing values are reported instead of invented.',
              ),
              const SizedBox(height: 14),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: questions
                    .map((question) => OutlinedButton(
                          onPressed: asking ? null : () => askAgent(question),
                          child: Text(question),
                        ))
                    .toList(),
              ),
              if (asking) ...[
                const SizedBox(height: 16),
                const LinearProgressIndicator(),
              ],
              if (agentReply != null) ...[
                const SizedBox(height: 16),
                SelectableText(agentReply!),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Future<void> askAgent(String question) async {
    setState(() {
      asking = true;
      error = null;
    });
    try {
      final result = await post('/api/v1/agent/chat', {'message': question});
      setState(() {
        agentReply = result['response']?.toString() ?? 'No response was returned.';
        asking = false;
      });
    } catch (exception) {
      setState(() {
        error = 'AI assistant unavailable: $exception';
        asking = false;
      });
    }
  }
}
