import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    Horizon {}
    property string page: ""
    property bool motion: Quickshell.env("YUUN_REDUCE_MOTION") !== "1"
    readonly property string helper: Quickshell.shellDir + "/service.py"
    function toggle(name) {
        page = page === name ? "" : name
    }
    property string proposal: ""
    readonly property var actions: ({"louder":"음량 +5%", "softer":"음량 −5%", "mute":"음소거 전환",
                                    "brighter":"밝기 +5%", "dimmer":"밝기 −5%"})
    onPageChanged: {
        if (page === "settings") {
            feedback.text = ""
            meter.running = true
        }
        if (page === "ai") status.running = true
        proposal = ""
        agent.discard = true
        reply.text = "입력한 질문만 전송합니다. 설정 변경은 승인 후 적용됩니다."
        field.text = ""
        if (page === "apps" || page === "ai")
            Qt.callLater(() => field.forceActiveFocus())
        else if (page === "settings")
            Qt.callLater(() => mute.forceActiveFocus())
    }
    IpcHandler {
        target: "yuun"
        function apps(): void { root.toggle("apps") }
        function settings(): void { root.toggle("settings") }
        function ai(): void { root.toggle("ai") }
        function state(): string { return root.page || "closed" }
    }
    SystemClock { id: clock; precision: SystemClock.Minutes }
    PanelWindow {
        id: dock
        anchors.bottom: true
        margins.bottom: 12
        implicitWidth: bar.width + 20
        implicitHeight: 68
        color: "transparent"
        Rectangle {
            anchors.fill: parent
            radius: 34
            color: "#211e29"
            border.color: "#514958"
            Row {
                id: bar
                anchors.centerIn: parent
                spacing: 8
                Pill {
                    label: "✦  yuun"
                    tone: "#d1baff"; ink: "#32195a"
                    selected: root.page === "apps"
                    motion: root.motion
                    onChosen: root.toggle("apps")
                }
                ListView {
                    width: Math.min(contentWidth, Math.max(0, dock.screen.width - 440))
                    height: 48
                    clip: true
                    orientation: ListView.Horizontal
                    spacing: 6
                    model: ToplevelManager.toplevels
                    delegate: Pill {
                        required property var modelData
                        label: modelData.title || modelData.appId
                        width: 122
                        selected: modelData.activated
                        motion: root.motion
                        onChosen: { root.page = ""; modelData.activate() }
                    }
                    WheelHandler {
                        onWheel: event => parent.contentX = Math.max(0, Math.min(parent.contentWidth - parent.width, parent.contentX - event.angleDelta.y))
                    }
                }
                Pill {
                    label: "AI  ✧"
                    tone: "#ffc7a2"; ink: "#532907"
                    motion: root.motion
                    selected: root.page === "ai"
                    onChosen: root.toggle("ai")
                }
                Pill {
                    label: Qt.formatTime(clock.date, "hh:mm") + "   설정"
                    motion: root.motion
                    selected: root.page === "settings"
                    onChosen: root.toggle("settings")
                }
            }
        }
    }
    Process {
        id: meter
        command: ["python3", root.helper, "levels"]
        stdout: StdioCollector { onStreamFinished: deviceState.text = text.trim() }
    }
    Process {
        id: status
        command: ["python3", root.helper, "status"]
        stdout: StdioCollector { onStreamFinished: modelState.text = text.trim() }
    }
    Process {
        id: control
        function run(action) {
            if (running) return
            command = ["python3", root.helper, action]
            running = true
        }
        stdout: StdioCollector {
            onStreamFinished: {
                feedback.text = text.trim()
                if (root.page === "settings") meter.running = true
                if (root.page === "ai") reply.text = text.trim()
            }
        }
    }
    Process {
        id: agent
        command: ["python3", root.helper, "ask"]
        stdinEnabled: true
        property string prompt
        property bool discard: true
        onStarted: { write(prompt + "\n"); prompt = "" }
        stdout: StdioCollector {
            onStreamFinished: {
                if (agent.discard) return
                try {
                    const data = JSON.parse(text)
                    reply.text = data.action ? data.answer : "AI · " + data.answer
                    root.proposal = data.action
                } catch (error) { reply.text = "응답을 읽을 수 없습니다." }
            }
        }
    }
    PanelWindow {
        id: panel
        screen: dock.screen
        anchors.bottom: true
        exclusionMode: ExclusionMode.Ignore
        margins.bottom: 92
        WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
        visible: root.page !== ""
        implicitWidth: Math.min(492, screen.width - 24)
        implicitHeight: root.page === "settings" ? 286 : 432
        color: "transparent"
        Rectangle {
            id: card
            anchors.fill: parent
            color: "#25212f"
            radius: 32
            border.color: "#554c64"
            Keys.onEscapePressed: root.page = ""
            Connections {
                target: root
                function onPageChanged() { if (root.page && root.motion) enter.restart() }
            }
            NumberAnimation {
                id: enter
                target: card; property: "scale"
                from: 0.94; to: 1; duration: 220; easing.type: Easing.OutCubic
            }
            transformOrigin: Item.Bottom
            Column {
                x: 24; y: 22; width: parent.width - 48; spacing: 12
                Item {
                    width: parent.width; height: 48
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.page === "ai" ? "로컬 AI" : root.page === "apps" ? "앱 열기" : "빠른 설정"
                        font.pixelSize: 25; font.bold: true; color: "#f6eeff"
                    }
                    Text {
                        id: modelState
                        visible: root.page === "ai"
                        anchors.centerIn: parent
                        color: "#d1baff"; font.pixelSize: 14
                    }
                    Pill { anchors.right: parent.right; label: "×"; motion: root.motion; onChosen: root.page = "" }
                }
                Rectangle {
                    visible: root.page !== "settings"
                    width: parent.width; height: 54; radius: 18; color: "#393345"
                    border.color: field.activeFocus ? "#d1baff" : "transparent"
                    TextInput {
                        id: field
                        anchors.fill: parent; anchors.margins: 14
                        verticalAlignment: TextInput.AlignVCenter
                        clip: true; font.pixelSize: 16; color: "white"
                        maximumLength: 2000
                        Text {
                            visible: !field.text && !field.preeditText
                            text: root.page === "ai" ? "Ollama에 질문하기" : "앱 이름 검색"
                            color: "#cabfd8"; font: field.font
                        }
                        Keys.onDownPressed: event => {
                            event.accepted = root.page === "apps"
                            if (event.accepted) apps.moveSelection(1)
                        }
                        Keys.onUpPressed: event => {
                            event.accepted = root.page === "apps"
                            if (event.accepted) apps.moveSelection(-1)
                        }
                        onAccepted: {
                            if (root.page === "apps" && apps.count) apps.launch(apps.model[Math.max(0, apps.currentIndex)])
                            else if (root.page === "ai") send.chosen()
                        }
                    }
                }
                ListView {
                    id: apps
                    visible: root.page === "apps"
                    width: parent.width; height: 260; spacing: 4; clip: true
                    model: visible ? DesktopEntries.applications.values.filter(app =>
                        app.name.toLowerCase().includes(field.text.trim().toLowerCase())).sort((a, b) => a.name.localeCompare(b.name)) : []
                    onModelChanged: {
                        currentIndex = count ? 0 : -1
                        positionViewAtBeginning()
                    }
                    function moveSelection(delta) {
                        if (!count) return
                        currentIndex = Math.max(0, Math.min(count - 1, currentIndex + delta))
                        positionViewAtIndex(currentIndex, ListView.Contain)
                    }
                    function launch(app) { app.execute(); root.page = "" }
                    delegate: Pill {
                        required property var modelData
                        required property int index
                        selected: index === apps.currentIndex
                        label: modelData.name; width: apps.width
                        motion: root.motion
                        onChosen: apps.launch(modelData)
                    }
                    Text { visible: !apps.count; text: "검색 결과가 없습니다."; color: "#cabfd8" }
                }
                Column {
                    visible: root.page === "settings"; spacing: 12
                    Text { id: deviceState; color: "#a5ebce"; font.pixelSize: 16 }
                    Row {
                        spacing: 8
                        Pill { id: mute; width: 168; label: "음소거 전환"; motion: root.motion; onChosen: control.run("mute") }
                        Pill { width: 130; label: "음량 −"; motion: root.motion; onChosen: control.run("softer") }
                        Pill { width: 130; label: "음량 +"; motion: root.motion; onChosen: control.run("louder") }
                    }
                    Row {
                        spacing: 8
                        Pill { width: 130; label: "밝기 −"; motion: root.motion; onChosen: control.run("dimmer") }
                        Pill { width: 130; label: "밝기 +"; motion: root.motion; onChosen: control.run("brighter") }
                        Pill { width: 168; label: "동작 줄이기"; motion: root.motion; selected: !root.motion; onChosen: root.motion = !root.motion }
                    }
                    Text { id: feedback; color: "#d9cee8"; font.pixelSize: 15 }
                }
                Column {
                    visible: root.page === "ai"; width: parent.width; spacing: 12
                    Pill {
                        id: send
                        label: agent.running ? "응답 대기 중…" : "로컬 Ollama로 보내기  ↗"
                        motion: root.motion
                        tone: "#ffc7a2"; ink: "#532907"
                        onChosen: {
                            if (!field.text.trim() || agent.running) return
                            root.proposal = ""
                            agent.discard = false
                            agent.prompt = field.text.trim()
                            reply.text = ""
                            field.text = ""
                            agent.running = true
                        }
                    }
                    Pill {
                        visible: root.proposal !== ""
                        label: "승인 및 적용 · " + (root.actions[root.proposal] || "")
                        tone: "#a5ebce"; ink: "#073629"; motion: root.motion
                        enabled: !control.running
                        onChosen: {
                            if (!root.proposal) return
                            control.run(root.proposal)
                            root.proposal = ""
                        }
                    }
                    Flickable {
                        width: parent.width; height: root.proposal ? 130 : 190; clip: true
                        contentHeight: reply.height
                        Text {
                            id: reply
                            width: parent.width; color: "#eee6f8"; font.pixelSize: 16
                            wrapMode: Text.Wrap; textFormat: Text.PlainText
                            onTextChanged: parent.contentY = 0
                        }
                    }
                }
            }
        }
    }
}
