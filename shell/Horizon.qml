import QtQuick
import Quickshell
import Quickshell.Wayland

PanelWindow {
    anchors { top: true; bottom: true; left: true; right: true }
    WlrLayershell.layer: WlrLayer.Background
    exclusionMode: ExclusionMode.Ignore
    color: "#191726"
    Canvas {
        anchors.fill: parent
        onPaint: {
            const ctx = getContext("2d")
            ctx.save()
            ctx.scale(width / 1440, height / 900)
            const sky = ctx.createLinearGradient(0, 0, 0, 900)
            sky.addColorStop(0, "#221c37")
            sky.addColorStop(0.53, "#766399")
            sky.addColorStop(1, "#f8af97")
            ctx.fillStyle = sky
            ctx.fillRect(0, 0, 1440, 900)
            ctx.beginPath()
            ctx.arc(976, 364, 115, 0, Math.PI * 2)
            ctx.fillStyle = "#ffd5b5"
            ctx.fill()
            function ridge(y, a, b, c, d, end, light, dark) {
                const g = ctx.createLinearGradient(0, y, 1440, end)
                g.addColorStop(0, light)
                g.addColorStop(1, dark)
                ctx.fillStyle = g
                ctx.beginPath()
                ctx.moveTo(0, y)
                ctx.bezierCurveTo(a, b, c, d, 1440, end)
                ctx.lineTo(1440, 900)
                ctx.lineTo(0, 900)
                ctx.closePath()
                ctx.fill()
            }
            ridge(628, 480, 770, 990, 270, 398, "#b485b0", "#614b85")
            ridge(402, 520, 358, 720, 852, 625, "#5d518c", "#ad769a")
            ridge(708, 758, 860, 1120, 410, 490, "#584779", "#3d315e")
            ridge(554, 540, 530, 850, 1080, 730, "#322945", "#19182b")
            ctx.restore()
        }
    }
}
