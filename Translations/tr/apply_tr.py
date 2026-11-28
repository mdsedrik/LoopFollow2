#!/usr/bin/env python3
"""LoopFollow2 Türkçe çeviri uygulayıcısı.

Derleme sırasında (GitHub Actions) çalışır; depodaki kaynak dosyaları kalıcı
olarak değiştirmez. Böylece ana projeden (loopandlearn/LoopFollow) gelen
güncellemeler çakışmadan alınabilir. Değişmiş veya yeni metinler İngilizce kalır.

Kullanım:  python3 Translations/tr/apply_tr.py [--check]
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from swiftlit import scan, groups, placeholder_text, interps  # noqa: E402

DIRS = ["LoopFollow", "LoopFollowLAExtension", "LoopFollowWatch",
        "LoopFollowWatchWidgets", "Shared", "WatchShared", "RemoteShared"]
SKIP_PARTS = ("/Log/", "/Storage/")

# Bağlamlar: bu durumlarda metin bir kod değeri olarak kullanılıyor olabilir.
RISKY_BEFORE = re.compile(
    r'(==|!=|===|!==|~=)\s*$'
    r'|\bcase\b[^:]*$'
    r'|[\w)\]?!]\[\s*$'
    r'|\.tag\(\s*$|"[\w.-]+"\s*:\s*$|defaultValue:\s*$'
    r'|(contains|hasPrefix|hasSuffix|starts\(with:|firstIndex\(of:|lastIndex\(of:|range\(of:|components\(separatedBy:|replacingOccurrences\(of:|rawValue:|forKey:|named:|systemName:|systemImage:|icon:|identifier:|domain:|forResource:|withIdentifier:|entityName:|Notification\.Name\()\s*\(?\s*$'
    r'|\.(log|debug|info|warning|error|notice|fault)\(\s*$')
RISKY_AFTER = re.compile(r'^\s*(==|!=|~=|\]|:\s*$)')
RISKY_LINE = re.compile(r'StorageValue\(|LogManager|\blog\(|print\(|NSLog|os_log|fatalError|preconditionFailure|assert|UserDefaults|keywords:|accessibilityIdentifier|dateFormat')
DISPLAY_BEFORE = re.compile(
    r'(Text|Button|Label|Toggle|Section|Picker|Stepper|LabeledContent|TextField|SecureField|navigationTitle|alert|confirmationDialog|DisclosureGroup|Link|Menu|ProgressView)\(\s*$')


def lit(tr, ins):
    def sub(m):
        n = int(m.group(1))
        return "\\(" + ins[n - 1] + ")" if 0 < n <= len(ins) else m.group(0)
    return '"' + re.sub(r'\{(\d+)\}', sub, tr) + '"'


def files():
    for d in DIRS:
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            for f in sorted(fs):
                p = os.path.join(dp, f)
                if f.endswith(".swift") and not any(s in p for s in SKIP_PARTS):
                    yield p


def ctx(src, g):
    ls = src.rfind("\n", 0, g["start"]) + 1
    le = src.find("\n", g["end"]); le = len(src) if le < 0 else le
    return src[ls:g["start"]], src[g["end"]:le], src[ls:le]


def main():
    check = "--check" in sys.argv
    tmap = json.load(open(os.path.join(HERE, "tr_map.json"), encoding="utf-8"))
    disp = json.load(open(os.path.join(HERE, "tr_display.json"), encoding="utf-8"))
    patches = json.load(open(os.path.join(HERE, "patches.json"), encoding="utf-8"))

    texts = {p: open(p, encoding="utf-8").read() for p in files()}

    # 1) Açık yamalar (orijinal metin üzerinde)
    pa = pm = 0
    for pt in patches:
        p = os.path.join(ROOT, pt["file"])
        if p not in texts or pt["old"] not in texts[p]:
            pm += 1; print("  [yama bulunamadı] %s: %s" % (pt["file"], pt["old"][:60])); continue
        texts[p] = texts[p].replace(pt["old"], pt["new"]); pa += 1

    # 2) Hassas metinler: herhangi bir yerde karşılaştırma vb. içinde geçenler
    sensitive = set()
    parsed = {}
    for p, src in texts.items():
        gs = groups(src, scan(src)); parsed[p] = gs
        for g in gs:
            b, a, line = ctx(src, g)
            if RISKY_BEFORE.search(b) or RISKY_AFTER.search(a):
                sensitive.add(placeholder_text(g["segs"]))

    # 3) Metin çevirisi
    done = skipped = 0
    for p, src in texts.items():
        out = []; last = 0
        for g in parsed[p]:
            en = placeholder_text(g["segs"])
            tr = tmap.get(en)
            if not tr:
                continue
            b, a, line = ctx(src, g)
            if RISKY_BEFORE.search(b) or RISKY_AFTER.search(a) or RISKY_LINE.search(line):
                skipped += 1; continue
            if en in sensitive and not DISPLAY_BEFORE.search(b):
                skipped += 1; continue
            out.append(src[last:g["start"]]); out.append(lit(tr, interps(g["segs"]))); last = g["end"]; done += 1
        if out:
            out.append(src[last:]); texts[p] = "".join(out)

    # 4) Kayıtlı enum adlarının ekranda Türkçe gösterimi
    target = os.path.join(ROOT, "LoopFollow", "Helpers", "Localizer.swift")
    body = ",\n".join('    "%s": "%s"' % (k, v) for k, v in sorted(disp.items()))
    texts[target] += ("\n\n// LoopFollow2 Türkçe: kayıtlı adların ekranda Türkçe gösterimi (derlemede eklenir)\n"
                      "private let _trDisplayMap: [String: String] = [\n" + body + ",\n]\n\n"
                      "func trDisplay(_ s: String) -> String { _trDisplayMap[s] ?? s }\n")

    if not check:
        for p, src in texts.items():
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(src)
    print("Türkçe: %d metin çevrildi, %d güvenlik için atlandı, %d yama uygulandı, %d yama bulunamadı." % (done, skipped, pa, pm))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # derlemeyi asla bu betik yüzünden durdurma
        print("::warning::Türkçe çeviri uygulanamadı: %r" % (e,))
