import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Lightweight, offline visual cue for the Chichewa meaning being heard.
/// It is thematic rather than verse-synchronized (recordings are not segmented).
class ChichewaContextVisual extends StatefulWidget {
  const ChichewaContextVisual({super.key, required this.title});
  final String title;

  @override
  State<ChichewaContextVisual> createState() => _ChichewaContextVisualState();
}

class _ChichewaContextVisualState extends State<ChichewaContextVisual>
    with SingleTickerProviderStateMixin {
  late final AnimationController _motion = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 5),
  )..repeat();

  @override
  void dispose() {
    _motion.dispose();
    super.dispose();
  }

  (String, String, String) _symbols(String title) {
    final t = title.toLowerCase();
    if (t.contains('yusuf')) return ('🌙', '⭐', '🌾');
    if (t.contains('maryam') || t.contains('mary')) return ('🌿', '✨', '🌸');
    if (t.contains('baqarah')) return ('🌱', '🌾', '🌙');
    if (t.contains('nu')) return ('🌊', '⛵', '☁️');
    if (t.contains('ibrahim')) return ('🕋', '🌙', '✨');
    if (t.contains('hajj')) return ('🕋', '🕌', '🌙');
    if (t.contains('luqman')) return ('🌳', '📖', '✨');
    return ('🕌', '🌙', '✨');
  }

  @override
  Widget build(BuildContext context) {
    final symbols = _symbols(widget.title);
    return AnimatedBuilder(
      animation: _motion,
      builder: (context, _) {
        final drift = math.sin(_motion.value * math.pi * 2) * 5;
        return Container(
          height: 154,
          width: double.infinity,
          margin: const EdgeInsets.only(bottom: 16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(24),
            border: Border.all(color: Colors.white.withValues(alpha: 0.12)),
            gradient: const LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [Color(0xFF174D3C), Color(0xFF08251C)],
            ),
          ),
          clipBehavior: Clip.antiAlias,
          child: Stack(
            alignment: Alignment.center,
            children: [
              Positioned(
                right: -20 + drift,
                top: -26,
                child: Container(
                  width: 130,
                  height: 130,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: const Color(0xFFB9D6C2).withValues(alpha: 0.06),
                  ),
                ),
              ),
              Positioned(
                bottom: 12,
                child: Text(
                  symbols.$1,
                  style: const TextStyle(fontSize: 64),
                ),
              ),
              Positioned(
                left: 44,
                top: 24 + drift,
                child: Text(symbols.$2, style: const TextStyle(fontSize: 28)),
              ),
              Positioned(
                right: 46,
                top: 30 - drift,
                child: Text(symbols.$3, style: const TextStyle(fontSize: 25)),
              ),
              Positioned(
                bottom: 10,
                left: 12,
                right: 12,
                child: Text(
                  'Illustrative visual · Chichewa meaning',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    color: Colors.white.withValues(alpha: 0.45),
                    fontSize: 9,
                    letterSpacing: 0.5,
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
