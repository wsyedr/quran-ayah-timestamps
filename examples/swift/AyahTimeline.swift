//
//  AyahTimeline.swift
//  Example Codable models and O(log n) ayah lookup for Quran Ayah Timestamps.
//  https://github.com/wsyedr/quran-ayah-timestamps
//

import Foundation

public struct ReciterTimings: Decodable, Sendable {
    public let id: String
    public let name: String
    public let style: String?
    public let riwayah: String
    public let riwayahName: String
    public let verseNumbering: String
    public let audioBaseURL: URL
    public let audioHost: String
    public let surahs: [SurahTimings]

    enum CodingKeys: String, CodingKey {
        case id, name, style, riwayah, surahs
        case riwayahName = "riwayah_name"
        case verseNumbering = "verse_numbering"
        case audioBaseURL = "audio_base_url"
        case audioHost = "audio_host"
    }
}

public struct SurahTimings: Decodable, Sendable {
    public let surah: Int
    public let file: String
    public let audioURL: URL
    public let timingsSource: String?
    public let timingsVersion: String?
    public let timingsStatus: String
    public let firstAyah: Int?
    public let ayahCount: Int
    public let matchesHafsCount: Bool
    public let ayahStartMs: [Int]
    public let note: String?

    enum CodingKeys: String, CodingKey {
        case surah, file, note
        case audioURL = "audio_url"
        case timingsSource = "timings_source"
        case timingsVersion = "timings_version"
        case timingsStatus = "timings_status"
        case firstAyah = "first_ayah"
        case ayahCount = "ayah_count"
        case matchesHafsCount = "matches_hafs_count"
        case ayahStartMs = "ayah_start_ms"
    }

    /// Returns the start time in seconds for a 1-based ayah number.
    public func startTime(forAyah ayah: Int) -> TimeInterval? {
        guard let firstAyah else { return nil }
        let index = ayah - firstAyah
        guard index >= 0 && index < ayahStartMs.count else { return nil }
        return TimeInterval(ayahStartMs[index]) / 1000.0
    }

    /// Returns the 1-based ayah playing at the given playback time (in seconds).
    public func ayah(at seconds: TimeInterval) -> Int? {
        guard let firstAyah, !ayahStartMs.isEmpty, seconds.isFinite else { return nil }
        let positionMs = Int(seconds * 1000.0)
        guard positionMs >= ayahStartMs[0] else { return nil }

        var low = 0
        var high = ayahStartMs.count
        while low < high {
            let mid = (low + high) / 2
            if ayahStartMs[mid] <= positionMs {
                low = mid + 1
            } else {
                high = mid
            }
        }
        return firstAyah + low - 1
    }
}
