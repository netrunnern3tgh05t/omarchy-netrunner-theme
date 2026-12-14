#!/usr/bin/env python3
"""Make Netrunner's copy of Omarchy's session startup cover
(shell/startup-cover.qml): the logo and progress bar that carry the boot
splash on, from login until the desktop is ready. The copy draws Netrunner's
wordmark (extras/splash/ui/Logo.qml, already decrypted) and the
"JACKING IN [███░░] NN%" bar instead of Omarchy's logo and plain bar.

  tools/splash-cover.py      writes extras/splash/cover/startup-cover.qml and
                             records the Omarchy file it came from in BASE
"""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OMARCHY = os.environ.get("OMARCHY_PATH", "/usr/share/omarchy")
SRC = os.path.join(OMARCHY, "shell", "startup-cover.qml")
OUT = os.path.join(HERE, "..", "extras", "splash", "cover")

src = open(SRC, encoding="utf-8").read()
s = src


def rep(old, new):
    global s
    assert s.count(old) == 1, f"not found once in {SRC}: {old[:60]!r}"
    s = s.replace(old, new)


rep('''          source: Util.fileUrl(Quickshell.env("OMARCHY_PATH") + "/default/splash/ui/Logo.qml")
          onLoaded: item.color = Qt.binding(() => Commons.Color.splashAccent)''',
    '''          source: Qt.resolvedUrl("netrunner/Logo.qml")
          onLoaded: {
            item.settled = true
            item.mono = "Noto Sans Mono"
            item.color = Qt.binding(() => Commons.Color.splashAccent)
            item.ink = Qt.binding(() => Commons.Color.urgent)
            item.text = Qt.binding(() => Commons.Color.splashForeground)
          }''')

bar_start = s.index('''        Rectangle {
          visible: root.barShown''')
bar_end = s.index('''      }
    }
  }

  SocketServer''')
s = s[:bar_start] + '''        // Netrunner: the boot splash's JACKING IN [███░░] NN% line, centred
        // where its password field and progress line sit.
        Text {
          visible: root.barShown
          readonly property int slots: 24
          readonly property int filled: Math.round(slots * root.progress)
          x: (parent.width - width) / 2
          y: logo.y + logo.height + 64 * cover.splashUnit - height / 2
          text: "JACKING IN [" + "█".repeat(filled) + "░".repeat(slots - filled) + "] "
            + String(Math.round(root.progress * 100)).padStart(3, " ") + "%"
          textFormat: Text.PlainText
          font.family: "Noto Sans Mono"
          font.pixelSize: 18 * cover.splashUnit
          color: Commons.Color.splashAccent
        }
''' + s[bar_end:]

os.makedirs(OUT, exist_ok=True)
header = ("// Netrunner's copy of Omarchy's shell/startup-cover.qml, made by\n"
          "// tools/splash-cover.py. Edit the tool, not this file.\n")
open(os.path.join(OUT, "startup-cover.qml"), "w", encoding="utf-8").write(header + s)
digest = hashlib.sha256(src.encode()).hexdigest()
open(os.path.join(OUT, "BASE"), "w").write(
    "# Omarchy's shell/startup-cover.qml this copy was made from\n"
    f"{digest}  startup-cover.qml\n")
print(os.path.join(OUT, "startup-cover.qml"))
