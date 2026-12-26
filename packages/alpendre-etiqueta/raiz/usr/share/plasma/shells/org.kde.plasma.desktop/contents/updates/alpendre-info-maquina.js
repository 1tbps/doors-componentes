// Alpendre OS: liga o widget "Nome e IP do computador" (org.alpendre.infomaquina) no canto
// de cima à direita da área de trabalho. O Plasma roda este script uma vez por usuário;
// quem já tem o widget (ou o tirou depois) não é alterado.
var largura = gridUnit * 22
var altura = gridUnit * 10
var areas = desktops()
for (var i = 0; i < areas.length; i++) {
    var area = areas[i]
    if (area.widgets("org.alpendre.infomaquina").length > 0) {
        continue
    }
    var tela = screenGeometry(area.screen)
    var w = area.addWidget("org.alpendre.infomaquina",
                           Math.max(0, tela.width - largura - gridUnit), gridUnit,
                           largura, altura)
}
