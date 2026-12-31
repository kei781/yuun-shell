import QtQuick

Rectangle {
    id: button
    property string label
    property color tone: "#383441"
    property color ink: "#f6efff"
    property bool selected: false
    property bool motion: true
    signal chosen()
    implicitHeight: 48
    implicitWidth: Math.max(48, caption.implicitWidth + 32)
    radius: selected ? 15 : 24
    color: selected ? "#a5ebce" : pointer.containsMouse ? Qt.lighter(tone, 1.15) : tone
    border.width: activeFocus ? 2 : 0
    border.color: "#ac92ff"
    scale: pointer.pressed ? 0.94 : 1
    Behavior on radius { NumberAnimation { duration: button.motion ? 180 : 0; easing.type: Easing.OutCubic } }
    Behavior on scale { NumberAnimation { duration: button.motion ? 140 : 0; easing.type: Easing.OutCubic } }
    Behavior on color { ColorAnimation { duration: button.motion ? 140 : 0 } }
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: label
    Accessible.onPressAction: chosen()
    Keys.onReturnPressed: chosen()
    Keys.onSpacePressed: chosen()
    Text {
        id: caption
        anchors.centerIn: parent
        width: Math.min(implicitWidth, parent.width - 20)
        elide: Text.ElideRight
        textFormat: Text.PlainText
        text: button.label
        color: button.selected ? "#073629" : button.ink
        font.pixelSize: 15
        font.weight: Font.DemiBold
    }
    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: button.chosen()
    }
}
