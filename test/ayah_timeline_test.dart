import 'package:flutter_test/flutter_test.dart';
import 'package:werenga/features/player/visualisation/ayah_timeline.dart';

void main() {
  group('AyahTimeline', () {
    AyahTimeline timeline({String status = 'reviewed'}) => AyahTimeline(
          surahNumber: 18,
          recordingPath: 'assets/audio/surah-kahf-full.m4a',
          reviewStatus: status,
          sections: {
            AyahAudioSection.arabic: const [
              AyahInterval(ayah: 1, startMs: 1000, endMs: 5000, reviewed: true),
              AyahInterval(ayah: 2, startMs: 5200, endMs: 9000, reviewed: true),
            ],
            AyahAudioSection.chichewa: const [
              AyahInterval(ayah: 1, startMs: 60000, endMs: 65000, reviewed: true),
            ],
          },
        );

    test('resolves reviewed Arabic and Chichewa intervals separately', () {
      expect(timeline().ayahAt(2000, AyahAudioSection.arabic), 1);
      expect(timeline().ayahAt(7000, AyahAudioSection.arabic), 2);
      expect(timeline().ayahAt(62000, AyahAudioSection.chichewa), 1);
      expect(timeline().ayahAt(62000, AyahAudioSection.arabic), isNull);
    });

    test('returns no Ayah in gaps or outside reviewed intervals', () {
      expect(timeline().ayahAt(5000, AyahAudioSection.arabic), isNull);
      expect(timeline().ayahAt(5100, AyahAudioSection.arabic), isNull);
      expect(timeline().ayahAt(-1, AyahAudioSection.arabic), isNull);
    });

    test('does not resolve intervals until the whole timeline is reviewed', () {
      expect(
        timeline(status: 'unverified').ayahAt(2000, AyahAudioSection.arabic),
        isNull,
      );
    });

    test('rejects overlapping intervals', () {
      expect(
        () => AyahTimeline(
          surahNumber: 18,
          recordingPath: 'assets/audio/surah-kahf-full.m4a',
          reviewStatus: 'reviewed',
          sections: {
            AyahAudioSection.arabic: const [
              AyahInterval(ayah: 1, startMs: 0, endMs: 3000, reviewed: true),
              AyahInterval(ayah: 2, startMs: 2500, endMs: 5000, reviewed: true),
            ],
          },
        ),
        throwsArgumentError,
      );
    });

    test('rejects invalid intervals and non-increasing Ayah order', () {
      expect(
        () => AyahTimeline(
          surahNumber: 18,
          recordingPath: 'audio.m4a',
          reviewStatus: 'reviewed',
          sections: {
            AyahAudioSection.arabic: const [
              AyahInterval(ayah: 2, startMs: 0, endMs: 1000, reviewed: true),
              AyahInterval(ayah: 1, startMs: 1000, endMs: 2000, reviewed: true),
            ],
          },
        ),
        throwsArgumentError,
      );
    });
  });
}
