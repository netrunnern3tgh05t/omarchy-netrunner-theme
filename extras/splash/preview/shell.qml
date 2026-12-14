import QtQuick
import Quickshell

// Desktop preview of the Netrunner boot splash (extras/splash/preview.sh):
// a stand-in for Omarchy's shell.qml that plays the boot by itself, with no
// disk to unlock. It types a key, fails once, types it again and jacks in.
// Escape quits at any point; it also quits by itself after the last step.
ShellRoot {
  id: root

  property string phase: "splash"
  property real progress: 0
  property string message: ""
  readonly property var colors: ({
    background: Quickshell.env("NR_BG") || "#1a1d20",
    foreground: Quickshell.env("NR_FG") || "#dfe4e6",
    accent: Quickshell.env("NR_ACCENT") || "#4cc26a",
    error: Quickshell.env("NR_ERROR") || "#f0524a"
  })
  readonly property Password password: Password {
    editable: root.phase === "password"
  }
  readonly property Layouts layouts: Layouts {
    layout: "us,pl"
  }

  function showPointer() {}
  function dismiss() { Qt.quit() }
  function submit() {}

  property int step: 0
  readonly property var script: [
    [2600, () => root.phase = "password"],
    [700, () => root.password.append("hunter")],
    [500, () => root.password.append("2")],
    [600, () => { root.password.take(); root.password.failed = true }],
    [1500, () => root.password.append("correct")],
    [600, () => root.password.append("horse")],
    [700, () => { root.password.take(); root.phase = "progress"; bar.start() }],
    [3800, () => Qt.quit()]
  ]

  Timer {
    id: player
    running: true
    interval: root.script[0][0]
    onTriggered: {
      root.script[root.step][1]()
      root.step += 1
      if (root.step < root.script.length) {
        interval = root.script[root.step][0]
        start()
      }
    }
  }

  NumberAnimation {
    id: bar
    target: root
    property: "progress"
    from: 0
    to: 1
    duration: 3400
    easing.type: Easing.OutQuad
  }

  Variants {
    model: Quickshell.screens

    Splash {
      required property var modelData
      screen: modelData
      shell: root
    }
  }
}
