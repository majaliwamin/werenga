/// Reviewed timing metadata for a recording's Arabic and Chichewa sections.
///
/// Timings are absolute offsets from the beginning of the audio file. An
/// interval is usable only after it has been reviewed. Missing or unreviewed
/// intervals deliberately resolve to no scene.
enum AyahAudioSection { arabic, chichewa }

class AyahInterval {
  const AyahInterval({
    required this.ayah,
    required this.startMs,
    required this.endMs,
    required this.reviewed,
  });

  final int ayah;
  final int startMs;
  final int endMs;
  final bool reviewed;

  bool get isValid =>
      ayah > 0 && startMs >= 0 && endMs > startMs;

  bool contains(int positionMs) =>
      reviewed && isValid && positionMs >= startMs && positionMs < endMs;
}

class AyahTimeline {
  AyahTimeline({
    required this.surahNumber,
    required this.recordingPath,
    required this.reviewStatus,
    required Map<AyahAudioSection, List<AyahInterval>> sections,
  }) : sections = Map.unmodifiable({
          for (final entry in sections.entries)
            entry.key: List<AyahInterval>.unmodifiable(entry.value),
        }) {
    if (surahNumber < 1 || recordingPath.trim().isEmpty) {
      throw ArgumentError('A valid Surah number and recording path are required.');
    }
    for (final intervals in this.sections.values) {
      _validateIntervals(intervals);
    }
  }

  final int surahNumber;
  final String recordingPath;
  final String reviewStatus;
  final Map<AyahAudioSection, List<AyahInterval>> sections;

  /// Returns an Ayah only when exactly one reviewed interval contains the
  /// current position. Overlaps are rejected at construction time.
  int? ayahAt(int positionMs, AyahAudioSection section) {
    if (positionMs < 0 || reviewStatus != 'reviewed') return null;
    for (final interval in sections[section] ?? const <AyahInterval>[]) {
      if (interval.contains(positionMs)) return interval.ayah;
    }
    return null;
  }

  static void _validateIntervals(List<AyahInterval> intervals) {
    final sorted = [...intervals]
      ..sort((a, b) => a.startMs.compareTo(b.startMs));
    var previousEnd = -1;
    var previousAyah = 0;
    for (final interval in sorted) {
      if (!interval.isValid || interval.startMs < previousEnd) {
        throw ArgumentError('Ayah intervals must be valid and non-overlapping.');
      }
      if (interval.ayah <= previousAyah) {
        throw ArgumentError('Ayah numbers must increase with time.');
      }
      previousEnd = interval.endMs;
      previousAyah = interval.ayah;
    }
  }
}
