import QtQuick
import Quickshell
import Quickshell.Wayland

// omarchy-netrunner-theme: Omarchy's Splash.qml (see extras/splash/README.md for
// the version it is based on) with the Netrunner look: the animated Logo.qml, a
// terminal-style unlock prompt and an ASCII progress bar. Input handling, the
// shell interface and the layout switcher are Omarchy's, unchanged.
//
// One screen of the splash, laid out as the Omarchy Plymouth theme laid it
// out: the logo centred, the unlock field 40px under it with the lock to its
// left, and the progress bar where the field was. Clicking the eye inside the
// field's right edge (or pressing Tab) toggles showing the password instead of
// dots, and the keyboard in the bottom-right corner (or Shift+Tab) switches
// the layout it is typed in. The boot splash (shell.qml) and the login screen
// (greeter.qml) both draw it, each as its `shell`, which all its screens share:
// `phase`, `progress`, `colors`, `password` (Password.qml), `layouts`
// (Layouts.qml), `submit()`, `dismiss()` and `showPointer()`, and the boot
// splash's `message` too.
PanelWindow {
  id: window

  required property var shell
  readonly property var colors: shell.colors
  readonly property Password password: shell.password
  readonly property Layouts layouts: shell.layouts

  anchors {
    top: true
    bottom: true
    left: true
    right: true
  }
  exclusionMode: ExclusionMode.Ignore
  WlrLayershell.layer: WlrLayer.Overlay
  WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
  WlrLayershell.namespace: "omarchy-splash"
  color: colors.background

  // The one font the boot image carries (etc/initcpio/install/omarchy-splash),
  // at the same path in the real root for the login screen.
  FontLoader {
    id: mono
    source: "file:///usr/share/fonts/noto/NotoSansMono-Regular.ttf"
  }

  // No cursor over the splash, as over Plymouth's, until the pointer moves
  // while the field is up, for the eye. The compositor hides it again once it
  // rests or a key is typed (shell.qml, greeter.lua). A compositor entering
  // the window under a pointer that stays put doesn't count as a move, nor
  // does one from before the field last came up.
  MouseArea {
    id: pointer

    property point last: Qt.point(NaN, NaN)
    property bool moved: false

    anchors.fill: parent
    acceptedButtons: Qt.NoButton
    hoverEnabled: true
    cursorShape: field.visible && moved ? Qt.ArrowCursor : Qt.BlankCursor
    onPositionChanged: mouse => {
      if (field.visible && !isNaN(last.x) && (mouse.x !== last.x || mouse.y !== last.y)) moved = true
      last = Qt.point(mouse.x, mouse.y)
    }
    onMovedChanged: if (moved) window.shell.showPointer()
  }

  function reveal(shown, held) {
    password.revealHeld = !!held && shown && field.visible
    password.revealed = shown && field.visible
  }

  Logo {
    id: logo
    anchors.centerIn: parent
    // Narrower than the logo on a portrait screen at scale 2.
    width: Math.min(810, parent.width - 80)
    height: width * 19 / 81
    color: window.colors.accent
    ink: window.colors.error
    text: window.colors.foreground
    mono: mono.name
  }

  // The unlock prompt: > DECRYPT KEY: ****** with a blinking block cursor.
  // Tab (or clicking [TAB] SHOW) shows the key itself.
  Item {
    id: field
    visible: window.shell.phase === "password"
    onVisibleChanged: if (!visible) {
      pointer.moved = false
      window.reveal(false)
    }
    width: Math.min(640, parent.width - 80)
    height: 48
    x: (parent.width - width) / 2
    y: logo.y + logo.height + 40

    readonly property color color: window.password.failed ? window.colors.error : window.colors.foreground
    readonly property int shownChars: Math.max(0, Math.floor((prompt.width - label.width - hint.width - 40) / 12))

    Item {
      id: prompt
      anchors.fill: parent

      Text {
        id: label
        anchors.verticalCenter: parent.verticalCenter
        text: window.password.failed ? "> ACCESS DENIED. KEY:" : "> DECRYPT KEY:"
        textFormat: Text.PlainText
        font.family: mono.name
        font.pixelSize: 20
        color: window.password.failed ? window.colors.error : window.colors.accent
      }

      Text {
        id: typed
        x: label.width + 12
        anchors.verticalCenter: parent.verticalCenter
        readonly property var chars: [...window.password.text]
        // The end of the key stays in view once it outgrows the line.
        text: window.password.revealed
          ? chars.slice(-field.shownChars).join("")
          : "•".repeat(Math.min(chars.length, field.shownChars))
        textFormat: Text.PlainText
        font.family: mono.name
        font.pixelSize: 20
        color: window.colors.foreground
      }

      Rectangle {
        x: typed.x + typed.contentWidth + 2
        anchors.verticalCenter: parent.verticalCenter
        width: 11
        height: 22
        color: field.color
        visible: cursorBlink.on
      }

      Timer {
        id: cursorBlink
        property bool on: true
        interval: 530
        repeat: true
        running: field.visible
        onTriggered: on = !on
      }

      Text {
        id: hint
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        text: window.password.revealed ? "[TAB] HIDE" : "[TAB] SHOW"
        textFormat: Text.PlainText
        font.family: mono.name
        font.pixelSize: 14
        color: Qt.alpha(window.colors.foreground, 0.45)

        MouseArea {
          anchors.fill: parent
          anchors.margins: -8
          onClicked: window.reveal(!window.password.revealed)
        }
      }
    }

    // An underline, like a terminal's input line.
    Rectangle {
      anchors.bottom: parent.bottom
      width: parent.width
      height: 2
      color: Qt.alpha(field.color, 0.35)
    }
  }

  // The layout the password is typed in, while there is another to switch to,
  // which a click, tap or Shift+Tab does.
  Item {
    id: layoutIndicator
    anchors.right: parent.right
    anchors.bottom: parent.bottom
    anchors.margins: 32
    width: toggle.width
    height: toggle.height
    visible: field.visible && window.layouts.count > 1

    property color tint: window.colors.foreground

    ColorAnimation {
      id: layoutFlash
      target: layoutIndicator
      property: "tint"
      from: window.colors.accent
      to: window.colors.foreground
      duration: 450
      easing.type: Easing.OutQuad
    }

    Connections {
      target: window.layouts
      function onIndexChanged() {
        if (field.visible) layoutFlash.restart()
      }
    }

    Row {
      id: toggle
      spacing: 10

      Text {
        anchors.verticalCenter: parent.verticalCenter
        text: window.layouts.label
        textFormat: Text.PlainText
        font.family: mono.name
        font.pixelSize: 16
        color: layoutIndicator.tint
      }

      Keyboard {
        anchors.verticalCenter: parent.verticalCenter
        height: 14
        color: layoutIndicator.tint
      }
    }

    MouseArea {
      anchors.fill: parent
      anchors.margins: -8
      onClicked: {
        window.layouts.next()
        window.password.touchReveal()
      }
    }
  }

  // After Enter: JACKING IN [██████████░░░░░░] 62%
  Text {
    visible: window.shell.phase === "progress"
    readonly property int slots: 24
    readonly property int filled: Math.round(slots * window.shell.progress)
    x: (parent.width - width) / 2
    y: field.y + (field.height - height) / 2
    text: "JACKING IN [" + "█".repeat(filled) + "░".repeat(slots - filled) + "] "
      + String(Math.round(window.shell.progress * 100)).padStart(3, " ") + "%"
    textFormat: Text.PlainText
    font.family: mono.name
    font.pixelSize: 18
    color: window.colors.accent
  }

  // A boot hook's message, under the field or the bar.
  Text {
    x: (parent.width - width) / 2
    y: field.y + field.height + 24
    width: Math.min(implicitWidth, parent.width - 80)
    text: window.shell.message ?? ""
    textFormat: Text.PlainText
    elide: Text.ElideRight
    font.family: mono.name
    font.pixelSize: 16
    color: window.colors.foreground
  }

  // Keys arrive through an invisible TextInput rather than a plain Item
  // because Qt runs dead-key compose only for an item that takes an input
  // method; composed text lands in `text`. Every key event is handled here,
  // so the TextInput never edits on its own.
  TextInput {
    width: 1
    height: 1
    opacity: 0
    focus: true
    echoMode: TextInput.Password

    onTextChanged: {
      if (text === "") return
      window.password.append(text)
      text = ""
    }

    // Plymouth's line editing, but for Ctrl+C and Ctrl+D, which clear rather
    // than cancel the prompt (that dropped Plymouth's boot to the emergency
    // shell). Alt+F8 is the Windows sign-in screen's shortcut; Qt's key repeat
    // releases F8 too. Tab toggles visibility and Shift+Tab cycles layouts
    // when more than one is configured. Escape (or Ctrl+[) is the shell's to
    // handle.
    Keys.onReleased: event => {
      if (event.key === Qt.Key_F8 && !event.isAutoRepeat && window.password.revealHeld) {
        window.reveal(false)
      }
    }
    Keys.onPressed: event => {
      event.accepted = true
      const action = window.password.actionForKey(
        event.key, event.modifiers, event.text, event.isAutoRepeat,
        field.visible, window.layouts.count
      )
      if (action === "toggleReveal") {
        window.reveal(!window.password.revealed)
      } else if (action === "nextLayout") {
        window.layouts.next()
        window.password.touchReveal()
      } else if (action === "reveal") {
        window.reveal(true, true)
      } else if (action === "dismiss") {
        window.shell.dismiss()
      } else if (action === "submit") {
        window.shell.submit()
      } else if (action === "removeLast") {
        window.password.removeLast()
      } else if (action === "clear") {
        window.password.clear()
      } else if (action === "append") {
        window.password.append(event.text)
      }
    }
  }
}
