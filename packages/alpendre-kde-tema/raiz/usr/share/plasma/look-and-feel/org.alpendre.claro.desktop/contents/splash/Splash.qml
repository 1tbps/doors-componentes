/*
    Alpendre OS: tela de apresentação (logo ao entrar no Plasma): Biblioteca mágica (de dia no tema
    Claro, de noite no Escuro) com o logo e os cinco pontos da tela de inicialização (Plymouth).
    Baseada no Splash.qml do Breeze (SPDX-FileCopyrightText: 2014 Marco Martin, GPL-2.0-or-later).
*/
import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    color: "#0a1421"

    property int stage

    onStageChanged: {
        if (stage == 2) {
            introAnimation.running = true;
        } else if (stage == 5) {
            introAnimation.target = pontos;
            introAnimation.from = 1;
            introAnimation.to = 0;
            introAnimation.running = true;
        }
    }

    Item {
        id: content
        anchors.fill: parent
        opacity: 0

        Image {
            anchors.fill: parent
            source: "images/fundo.jpg"
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }

        Image {
            id: marca
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.round(parent.height * 0.76)
            width: Math.min(sourceSize.width, parent.width * 0.32)
            fillMode: Image.PreserveAspectFit
            source: "images/marca.png"
            asynchronous: true
        }

        Row {
            id: pontos
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: marca.bottom
            anchors.topMargin: Math.round(root.height * 0.04)
            spacing: 14
            property int ativo: 0
            Repeater {
                model: 5
                Rectangle {
                    width: 14; height: 14; radius: 7
                    color: "#f0f4f8"
                    opacity: {
                        let fase = (pontos.ativo - index + 5) % 5;
                        return Math.max(0.25, 1 - fase / 2.2);
                    }
                    Behavior on opacity { NumberAnimation { duration: 150 } }
                }
            }
            Timer {
                interval: 200; repeat: true
                running: Kirigami.Units.longDuration > 1
                onTriggered: pontos.ativo = (pontos.ativo + 1) % 5
            }
        }
    }

    OpacityAnimator {
        id: introAnimation
        running: false
        target: content
        from: 0
        to: 1
        duration: Kirigami.Units.veryLongDuration * 2
        easing.type: Easing.InOutQuad
    }
}
