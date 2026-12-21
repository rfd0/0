from pathlib import Path
import re
import shutil

MASTER_M3U = Path(r"D:\APKs\Laptop APKs\M3U\11222026,m3u")
OUTPUT_M3U = Path(r"D:\APKs\Laptop APKs\M3U\11222026_edited.m3u")
BACKUP_M3U = Path(r"D:\APKs\Laptop APKs\M3U\11222026,m3u.bak")

# Set to an incoming/new M3U path to merge new listings into MASTER_M3U,
# or leave as None to re-group/sort MASTER_M3U directly.
INCOMING_M3U: Path | None = None

PROMOTE_TO_MASTER = True
ADD_GROUP_TITLE = False
SORT_BY_GROUP = True

GROUP_MAP: dict[str, str] = {
    "Series Shorts": "Series",
    "Series Ziyarats": "Series",
    "Series Duaas": "Series",
    "YT Series": "Series",
    "Series Duaa Ramadhan": "YT Ramadhan",
    "Movies YT Shia": "Movies",
    "YT Movies": "Movies",
    "YT Other": "Movies",
    "VOD": "Movies",
    "VOD Duaas": "Movies",
    "VOD Quran": "Movies",
    "Vod Shorts": "Movies",
    "YT Stories": "Movies",
    "YT Shorts": "Movies",
    "YT Relaxation - Croatia": "YT Relaxation - World",
    "Live Duaas": "Live 79999-Arabic",
    "Live Sermons": "Live 79999-Arabic",
    "Live Munajats": "Live 79999-Arabic",
    "Live Ziyarats": "Live 79999-Arabic",
}

ZYARAT_FIGURE_RULES: list[tuple[str, str]] = [
    (
        r"الحسين|حسين|الأربعينية|الاربعينية|مشاية|لبكاء|محرم|1445|عزاء|كربلا|كربلاء|القاسم|\b(hussain|hussein|arbaeen|arba'een|muharram|karbala|qasim)\b",
        "YT Zyaarat - Hussain",
    ),
    (
        r"العباس|عباس|الفضل|فضل|\b(abbas|fadl|abulfadl)\b",
        "YT Zyaarat - Abbas",
    ),
    (
        r"فاطمة|الزهراء|زهراء|فاطمه|البتول|بتول|\b(fatima|fatimah|zahra|al-?zahra|batool|batul)\b",
        "YT Zyaarat - Fatima",
    ),
    (
        r"زينب|\b(zainab|zaynab)\b",
        "YT Zyaarat - Zainab",
    ),
    (
        r"الحسن|حسن|\b(hassan|hasan)\b",
        "YT Zyaarat - Hassan",
    ),
    (
        r"السجاد|سجاد|زين العابدين|\b(sajjad|zain\s*al-?abideen)\b",
        "YT Zyaarat - Sajjad",
    ),
    (
        r"الباقر|باقر|\b(baqir|baqer)\b",
        "YT Zyaarat - Baqir",
    ),
    (
        r"الصادق|صادق|\b(saddiq|sadiq)\b",
        "YT Zyaarat - Saddiq",
    ),
    (
        r"الكاظم|كاظم|بغداد|براثا|جامع|محراب|\b(kadhim|kazim|baghdad|baratha)\b",
        "YT Zyaarat - Kadhim",
    ),
    (
        r"الرضا|رضا|\b(ridha|riza|reza)\b",
        "YT Zyaarat - Ridha",
    ),
    (
        r"الجواد|جواد|التقي|تقي|\b(jawaad|jawad|taqi)\b",
        "YT Zyaarat - Jawaad",
    ),
    (
        r"الهادي|هادي|النقي|نقي|\b(hadi|naqi)\b",
        "YT Zyaarat - Hadi",
    ),
    (
        r"العسكري|عسكري|\b(askari)\b",
        "YT Zyaarat - Askari",
    ),
    (
        r"المهدي|مهدي|القائم|قائم|الحجة|الحجه|\b(mahdi|qaem|qaim)\b",
        "YT Zyaarat - Mahdi",
    ),
    (
        r"النبي|الرسول|محمد|نبي|المصطفى|مصطفى|\b(prophet|muhammad|mustafa)\b",
        "YT Zyaarat - Prophet",
    ),
    (
        r"النجف|الأشرف|الاشرف|العلوية|المقدسة|العتبة|الغدير|الكوفة|علي|عليا|على|لأمير|لامير|أمير المؤمنين|امير المؤمنين|\b(najaf|kufa|ghadir|ghadeer|ali)\b",
        "YT Zyaarat - Ali",
    ),
]

ZYARAT_GENERAL_PATTERN = (
    r"\b(zyaarat|ziyarat|zyarat|ziyarats|zyaarats|shrine|shrines|ahl\s*al-?bayt)\b|"
    r"زيارة|زيارات|صحن|حرم|قبة|الإمام|الامام|المؤمنين|أهل البيت|اهل البيت|"
    r"ذاكرة|مدينة|الأحداث|الاحداث|تلكم|كيف|اللون|الأحمر|الاحمر|بصمات"
)

RELAXATION_LOCATION_RULES: list[tuple[str, str]] = [
    (
        r"\b(usa|united states|america|american|chicago|california|havasupai|new york|hawaii|alaska|utah|arizona|colorado|florida|texas|seattle|miami|san francisco|los angeles|grand canyon|yellowstone|yosemite)\b",
        "YT Relaxation - USA",
    ),
    (
        r"\b(fiji|fijian|maldives|bora bora|tahiti|hawaii|bali|phuket|mauritius|seychelles)\b",
        "YT Relaxation - Islands",
    ),
    (
        r"\b(croatia|croatian|adriatic|dubrovnik|split|zagreb|istria|viz|norway|norwegian|iceland|icelandic|switzerland|swiss|alps|scotland|scottish|ireland|irish|japan|japanese|new zealand|canada|canadian|banff|italy|italian|greece|greek|spain|spanish)\b",
        "YT Relaxation - World",
    ),
]

OTHER_YT_RULES: list[tuple[str, str]] = [
    (
        r"\b(quran|koran|surah|sura|yaseen|yasin|tilawah|tilawa|recitation)\b|قرآن|القرآن|سورة|سور|تلاوة|مصحف|آية|آيات|يس|العالمين|عذبة",
        "YT Quran",
    ),
    (
        r"\b(duaa|dua|duaas|duas)\b|دعاء|أدعية|ادعية|ميثاق",
        "YT Duaa",
    ),
    (
        r"\b(munajaat|munajat|munajats)\b|مناجاة|مناجات",
        "YT Munajaat",
    ),
    (
        r"\b(movie|movies|film|films)\b|فيلم|أفلام|افلام|أنيميشن|انيميشن|مَخطوطات|مخطوطات|شبيه",
        "Movies",
    ),
    (
        r"\b(seriers|series|episode|episodes)\b|مسلسل|مسلسلات|حلقة|حلقات|سلسلة|الجزء|كاملة",
        "Series",
    ),
    (
        r"\b(sermon|sermons|khutba|khutbah|lecture|lectures)\b|خطبة|خطب|محاضرة|محاضرات",
        "YT Sermons",
    ),
    (
        r"\b(ramadhan|ramadan)\b|رمضان|رجب|المعظم",
        "YT Ramadhan",
    ),
    (
        r"\b(story|stories|tale|tales)\b|قصة|قصص|حكاية|حكايات",
        "Movies",
    ),
    (
        r"\b(short|shorts|#shorts)\b|شورت|قصير|قصيرة|مقاطع قصيرة",
        "Movies",
    ),
    (
        r"\b(slow|motion|4k|drone|drones|aerial)\b|بطيء|احترافي|تصوير|سينمائية|درون|طائرة|طائرة مسيرة|تصوير جوي|جودة|عالية",
        "YT Slow Motion & Drones",
    ),
]

DRONE_SLOWMO_PATTERN = (
    r"\b(slow|motion|4k|drone|drones|aerial)\b|"
    r"بطيء|احترافي|تصوير|سينمائية|درون|طائرة|طائرة مسيرة|تصوير جوي"
)

UNMATCHED_SERIES_GROUP = "Movies"
UNMATCHED_RELAXATION_GROUP = "YT Slow Motion & Drones"
ROUTE_ALL_DRONES_TO_SLOWMO = True

REGEX_FLAGS = re.IGNORECASE | re.UNICODE


def get_extinf_title(extinf_line: str) -> str:
    match = re.search(r",([^,]+)$", extinf_line)
    return match.group(1).strip() if match else extinf_line.strip()


def resolve_zyaarat_group(title: str) -> str | None:
    for pattern, target_group in ZYARAT_FIGURE_RULES:
        if re.search(pattern, title, REGEX_FLAGS):
            return target_group
    if re.search(ZYARAT_GENERAL_PATTERN, title, REGEX_FLAGS):
        return "YT Zyaarat"
    return None


def resolve_relaxation_group(title: str) -> str:
    for pattern, target_group in RELAXATION_LOCATION_RULES:
        if re.search(pattern, title, REGEX_FLAGS):
            return target_group
    return UNMATCHED_RELAXATION_GROUP


def parse_m3u(path: Path) -> tuple[list[str], list[dict]]:
    raw_lines = path.read_text(encoding="utf-8-sig").splitlines()
    header: list[str] = []
    blocks: list[dict] = []
    current: dict | None = None

    for raw in raw_lines:
        line = re.sub(r"(#EXTINF:-?\d+)(tvg-)", r"\1 \2", raw)
        if line.startswith("#EXTINF"):
            current = {"extinf": line, "group": "", "extra": []}
            blocks.append(current)
        elif current is None:
            header.append(line)
        else:
            grp_match = re.match(r"^#EXTGRP:\s*(.+)$", line)
            if grp_match:
                current["group"] = grp_match.group(1).strip()
            else:
                current["extra"].append(line)

    return header, blocks


def classify_title_and_group(title: str, orig_group: str) -> str:
    grp = GROUP_MAP.get(orig_group, orig_group)

    if grp == "Series YT Shia" or orig_group.startswith("Series YT Shia"):
        for pattern, target_group in OTHER_YT_RULES:
            if re.search(pattern, title, REGEX_FLAGS):
                return target_group
        zy_grp = resolve_zyaarat_group(title)
        if zy_grp:
            return zy_grp
        return UNMATCHED_SERIES_GROUP

    if orig_group.startswith("Series Relaxation"):
        return resolve_relaxation_group(title)

    if ROUTE_ALL_DRONES_TO_SLOWMO and re.search(DRONE_SLOWMO_PATTERN, title, REGEX_FLAGS):
        return "YT Slow Motion & Drones"

    return grp


def build_output_lines(header: list[str], blocks: list[dict]) -> list[str]:
    ordered = sorted(blocks, key=lambda b: b["group"].lower()) if SORT_BY_GROUP else blocks
    out: list[str] = list(header)

    for b in ordered:
        ext = b["extinf"]
        grp = b["group"]
        if ADD_GROUP_TITLE and grp:
            if re.search(r'group-title="[^"]*"', ext):
                ext = re.sub(r'group-title="[^"]*"', f'group-title="{grp}"', ext)
            elif re.match(r"^#EXTINF:[^,]*,", ext):
                ext = re.sub(r"(^#EXTINF:[^,]*)(,)", rf'\1 group-title="{grp}"\2', ext)

        out.append(ext)
        if grp:
            out.append(f"#EXTGRP:{grp}")
        out.extend(b["extra"])

    return out


def main() -> None:
    header, master_blocks = parse_m3u(MASTER_M3U)
    seen_streams: set[str] = set()
    for b in master_blocks:
        for extra_line in b["extra"]:
            stripped = extra_line.strip()
            if stripped and not stripped.startswith("#"):
                seen_streams.add(stripped)

    added_count = 0
    if INCOMING_M3U is not None:
        _, incoming_blocks = parse_m3u(INCOMING_M3U)
        for item in incoming_blocks:
            stream_urls = [x.strip() for x in item["extra"] if x.strip() and not x.strip().startswith("#")]
            if stream_urls and all(u in seen_streams for u in stream_urls):
                continue
            for u in stream_urls:
                seen_streams.add(u)
            master_blocks.append(item)
            added_count += 1

    for b in master_blocks:
        title_only = get_extinf_title(b["extinf"])
        b["group"] = classify_title_and_group(title_only, b["group"])

    out_lines = build_output_lines(header, master_blocks)
    OUTPUT_M3U.write_text("\n".join(out_lines) + "\n", encoding="utf-8")

    if PROMOTE_TO_MASTER:
        shutil.copy2(MASTER_M3U, BACKUP_M3U)
        shutil.copy2(OUTPUT_M3U, MASTER_M3U)

    group_counts: dict[str, int] = {}
    for line in out_lines:
        if line.startswith("#EXTGRP:"):
            g = line.split(":", 1)[1].strip()
            group_counts[g] = group_counts.get(g, 0) + 1

    total_extinf = sum(1 for line in out_lines if line.startswith("#EXTINF"))
    print(f"New listings merged: {added_count} | Total #EXTINF: {total_extinf} | Output bytes: {OUTPUT_M3U.stat().st_size}")
    print("=== All Groups (Alphabetical) ===")
    for name in sorted(group_counts):
        print(f"{group_counts[name]:6d} {name}")


if __name__ == "__main__":
    main()