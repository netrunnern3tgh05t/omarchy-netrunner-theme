import QtQuick

// omarchy-netrunner-theme: stands in for Omarchy's Logo.qml in the boot splash
// and the login screen (see extras/splash). A short jack-in boot log types out
// above, then the NETRUNNER wordmark decrypts out of flickering hex, cell by
// cell, and settles in red with a lit top edge. Every few seconds a row glitches
// sideways and a scan line sweeps down.
//
// Same interface as Omarchy's: the splash sets width/height (81:19) and
// `color`; Netrunner's Splash.qml also sets `ink` (the wordmark), `text`
// (the boot log) and `mono` (the one font the boot image carries).
Item {
  id: logo

  property color color: "#4cc26a"     // accent: OK tags, scan line
  property color ink: "#f0524a"       // the wordmark
  property color text: "#dfe4e6"
  property string mono: "monospace"

  width: 810
  height: 190

  readonly property var rows: [
    ".................................................................................................",
    "..#####......#######....#######....#######....#...#......#####......#####......#######....#######",
    ".#######....########...########...########...##...##....#######....#######....########...########",
    "###...###..###...........###.....###...###..###...###..###...###..###...###..###........###...###",
    "###...###..###...........###.....###...###..###...###..###...###..###...###..###........###...###",
    "###...###..###...........###.....###...###..###...###..###...###..###...###..###........###...###",
    "###...###..###...........###.....###...###..###...###..###...###..###...###..###........###...###",
    "###...###..###...#.......###.....###...###..###...###..###...###..###...###..###...#....###...###",
    "###...###..#######.......###.....########...###...###..###...###..###...###..#######....########.",
    "###...###..#######.......###.....#######....###...###..###...###..###...###..#######....#######..",
    "###...###..###...#.......###.....###........###...###..###...###..###...###..###...#....###......",
    "###...###..###...........###.....#########..###...###..###...###..###...###..###........#########",
    "###...###..###...........###.....#########..###...###..###...###..###...###..###........#########",
    "###...###..###...........###.....###...###..###...###..###...###..###...###..###........###...###",
    "###...###...########.....###.....###...###..###...###..###...###..###...###...########..###...###",
    ".##...##.....#######.....###.....###...###...#######....##...##....##...##.....#######..###...###",
    "..#...#..................##......###...###....#####......#...#......#...#...............###...###",
    ".................................###...##...............................................###...##.",
    ".................................###...#................................................###...#.."
  ]
  readonly property int cols: rows[0].length
  // Whole pixels per cell, so the blocks stay crisp.
  readonly property int cell: Math.max(2, Math.floor(Math.min(width / cols, height / rows.length)))
  readonly property int markWidth: cell * cols
  readonly property int markHeight: cell * rows.length

  // Seconds since the splash appeared, at 30 fps while anything moves.
  property real t: 0
  // The session's startup cover picks up where the boot splash left off: no
  // second boot log or decrypt, just the finished wordmark.
  property bool settled: false
  onSettledChanged: if (settled && t < lockEnd) t = lockEnd
  readonly property real logEnd: 1.1      // the boot log is typed by then
  readonly property real lockEnd: 2.3     // every cell has decrypted by then
  property var shift: []                  // per-row glitch offsets, in cells
  property real nextGlitch: 3.5

  readonly property var cells: {
    const out = []
    // A fixed pseudo-random sequence: the same decrypt every boot.
    let seed = 7
    const rand = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648 }
    for (let r = 0; r < rows.length; r++) {
      for (let c = 0; c < cols; c++) {
        if (rows[r][c] !== "#") continue
        const top = r === 0 || rows[r - 1][c] !== "#"
        // Columns decrypt left to right with scatter.
        const delay = logEnd + (c / cols) * 0.8 + rand() * 0.45
        out.push({ r: r, c: c, top: top, delay: delay, seed: Math.floor(rand() * 997) })
      }
    }
    return out
  }

  readonly property var bootLog: [
    ["NETRUNNER BIOS v2.0 // NODE 07", ""],
    ["uplink ....................", "OK"],
    ["ice firmware ..............", "SPOOFED"],
    ["neural link ...............", "SYNCED"],
    ["identity ..................", "DECRYPTING"]
  ]

  Timer {
    interval: 33
    repeat: true
    running: true
    onTriggered: {
      logo.t += interval / 1000
      if (logo.t > logo.nextGlitch) {
        const s = []
        for (let r = 0; r < logo.rows.length; r++) s.push(Math.random() < 0.2 ? Math.round((Math.random() - 0.5) * 6) : 0)
        logo.shift = s
        if (logo.t > logo.nextGlitch + 0.14) {
          logo.shift = []
          logo.nextGlitch = logo.t + 3 + Math.random() * 3
        }
      }
    }
  }

  // The boot log, typed above the wordmark.
  Column {
    x: (logo.width - logo.markWidth) / 2
    anchors.bottom: mark.top
    anchors.bottomMargin: Math.max(18, logo.cell * 3)
    spacing: 4

    Repeater {
      model: logo.bootLog

      Row {
        required property var modelData
        required property int index
        readonly property real at: index * logo.logEnd / logo.bootLog.length
        visible: logo.t >= at
        spacing: 12

        Text {
          text: "[" + (parent.at * 0.73).toFixed(3).padStart(7, " ") + "]"
          font.family: logo.mono
          font.pixelSize: 15
          color: Qt.alpha(logo.text, 0.45)
        }
        Text {
          text: modelData[0]
          font.family: logo.mono
          font.pixelSize: 15
          color: Qt.alpha(logo.text, 0.8)
        }
        Text {
          readonly property bool working: modelData[1] === "DECRYPTING" && logo.t < logo.lockEnd
          text: working ? modelData[1] + ".".repeat(1 + Math.floor(logo.t * 6) % 3) : (modelData[1] === "DECRYPTING" ? "OK" : modelData[1])
          font.family: logo.mono
          font.pixelSize: 15
          color: modelData[1] === "SPOOFED" ? logo.ink : logo.color
        }
      }
    }
  }

  // The wordmark.
  Item {
    id: mark
    width: logo.markWidth
    height: logo.markHeight
    anchors.centerIn: parent

    Repeater {
      model: logo.cells

      Item {
        required property var modelData
        readonly property bool locked: logo.t >= modelData.delay
        x: (modelData.c + (logo.shift[modelData.r] ?? 0)) * logo.cell
        y: modelData.r * logo.cell
        width: logo.cell
        height: logo.cell

        Rectangle {
          anchors.fill: parent
          visible: parent.locked
          color: modelData.top ? Qt.lighter(logo.ink, 1.25) : logo.ink
        }

        // Still encrypted: a flickering hex digit, green or red.
        Text {
          anchors.centerIn: parent
          visible: !parent.locked && logo.t > logo.logEnd - 0.2
          text: "0123456789ABCDEF"[(modelData.seed + Math.floor(logo.t * 14)) % 16]
          font.family: logo.mono
          font.pixelSize: logo.cell * 1.4
          color: (modelData.seed + Math.floor(logo.t * 9)) % 3 === 0 ? logo.ink : logo.color
        }
      }
    }

    // A scan line sweeping down the wordmark.
    Rectangle {
      width: parent.width + logo.cell * 4
      x: -logo.cell * 2
      height: Math.max(2, logo.cell / 2)
      y: ((logo.t * 0.45) % 1.6) * parent.height
      visible: y < parent.height && logo.t > logo.lockEnd
      color: Qt.alpha(logo.color, 0.35)
    }
  }
}
