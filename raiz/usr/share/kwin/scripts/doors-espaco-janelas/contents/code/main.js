// Doors OS: janelas maximizadas no estilo do macOS.
// Quando a janela é maximizada, o script a "desmaximiza" e a coloca no tamanho da área útil
// menos um espaço (ESPACO px) em volta. Assim continuam os cantos redondos e a borda colorida,
// e o painel flutuante não encosta em nenhuma janela e continua flutuando.
// Maximizar de novo (botão, duplo clique no título, arrastar para cima) volta ao tamanho anterior.

var ESPACO = readConfig("espaco", 12);
var ESPACO_BAIXO = readConfig("espacoBaixo", 18);   // um pouco mais em baixo, para não encostar no painel flutuante
var TOLERANCIA = 48;            // apps de terminal arredondam o tamanho para caber as letras
var estado = {};                // por janela: normal (tamanho antes), alvo (tamanho com espaço)
var ocupado = false;

function chave(w) { return String(w.internalId); }

function ignorar(w) {
    return !w || !w.normalWindow || w.fullScreen || w.move || w.resize || !w.resizeable
        || ["plasmashell", "krunner", "ksmserver-logout-greeter"].indexOf(String(w.resourceClass)) >= 0;
}

function copia(r) { return { x: r.x, y: r.y, width: r.width, height: r.height }; }

function igual(a, b, tol) {
    return Math.abs(a.x - b.x) <= tol && Math.abs(a.y - b.y) <= tol
        && Math.abs(a.width - b.width) <= tol && Math.abs(a.height - b.height) <= tol;
}

function comEspaco(area) {
    return { x: area.x + ESPACO, y: area.y + ESPACO,
             width: area.width - 2 * ESPACO, height: area.height - ESPACO - ESPACO_BAIXO };
}

function aplicar(w, r) {
    ocupado = true;
    w.setMaximize(false, false);
    w.frameGeometry = r;
    ocupado = false;
}

function mudou(w) {
    if (ocupado || ignorar(w)) return;
    var k = chave(w);
    var s = estado[k] || (estado[k] = { normal: null, alvo: null });
    var g = copia(w.frameGeometry);
    var area = workspace.clientArea(KWin.MaximizeArea, w);

    if (igual(g, area, 0)) {
        // Acabou de maximizar
        if (s.alvo && s.normal) {           // já estava "maximizada com espaço": volta ao tamanho de antes
            var volta = s.normal;
            s.alvo = null;
            aplicar(w, volta);
        } else {
            s.alvo = comEspaco(area);
            aplicar(w, s.alvo);
        }
        return;
    }
    if (s.alvo) {
        if (igual(g, s.alvo, TOLERANCIA)) return;   // é o nosso tamanho (ou quase)
        if (s.normal && igual(g, s.normal, 0)) return;  // passo intermediário do desmaximizar
        s.alvo = null;                              // a pessoa moveu ou redimensionou
    }
    s.normal = g;
}

function ligar(w) {
    if (!w || !w.normalWindow) return;
    w.frameGeometryChanged.connect(function () { mudou(w); });
    w.maximizedChanged.connect(function () { mudou(w); });
    mudou(w);
}

workspace.windowList().forEach(ligar);
workspace.windowAdded.connect(ligar);
workspace.windowRemoved.connect(function (w) { delete estado[chave(w)]; });
