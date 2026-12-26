// Alpendre OS: nome do computador, domínio, IP, patrimônio e Service Tag no papel de parede
// (como o BGInfo). Os valores mostrados ficam em /etc/alpendre/info-maquina.conf.
// O texto vem de /usr/bin/alpendre-info-maquina, chamado a cada 10 segundos.
// Letra branca com contorno escuro fino e sombra suave, sem caixa: lê bem em qualquer papel.
import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    property var linhas: []
    readonly property string comando: "/usr/bin/alpendre-info-maquina"

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground | PlasmaCore.Types.ConfigurableBackground
    preferredRepresentation: fullRepresentation
    toolTipMainText: linhas.length > 0 ? linhas[0] : ""
    toolTipSubText: linhas.slice(1).join("\n")

    P5Support.DataSource {
        id: executar
        engine: "executable"
        connectedSources: []
        onNewData: (fonte, dados) => {
            const saida = (dados["stdout"] || "").trim();
            if (saida.length > 0) {
                root.linhas = saida.split("\n");
            }
            disconnectSource(fonte);
        }
    }

    Timer {
        interval: 10000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: executar.connectSource(root.comando)
    }

    fullRepresentation: Item {
        Layout.minimumWidth: Kirigami.Units.gridUnit * 10
        Layout.preferredWidth: Kirigami.Units.gridUnit * 22
        Layout.minimumHeight: coluna.implicitHeight

        ColumnLayout {
            id: coluna
            anchors.fill: parent
            spacing: 0
            // sombra suave atrás das letras
            layer.enabled: true
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: "#b0000000"
                shadowBlur: 0.5
                shadowHorizontalOffset: 1
                shadowVerticalOffset: 2
            }

            Repeater {
                model: root.linhas
                delegate: Text {
                    required property string modelData
                    required property int index
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignRight
                    text: modelData
                    color: "white"
                    // contorno escuro fino
                    style: Text.Outline
                    styleColor: "#99000000"
                    font.family: Kirigami.Theme.defaultFont.family
                    font.bold: true
                    font.pointSize: index === 0 ? Kirigami.Theme.defaultFont.pointSize * 1.6
                                                : Kirigami.Theme.defaultFont.pointSize * 1.1
                    elide: Text.ElideLeft
                }
            }

            // ocupa a sobra de altura, para as linhas ficarem juntas no alto
            Item {
                Layout.fillHeight: true
            }
        }
    }
}
