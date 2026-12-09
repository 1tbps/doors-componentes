// Doors OS: janelas maximizadas no estilo do macOS.
// Quando a janela é maximizada, o script a "desmaximiza" e a coloca no tamanho da área útil
// menos um espaço (ESPACO px) em volta. Assim continuam os cantos redondos e a borda colorida,
// e o painel flutuante não encosta em nenhuma janela e continua flutuando.
// Maximizar de novo (botão, duplo clique no título, arrastar para cima) volta ao tamanho anterior.
// Janelas lado a lado (arrastadas para a borda / Meta+setas) também ganham o espaço:
// nas bordas da tela o espaço inteiro, entre duas janelas metade de cada lado.

var ESPACO = readConfig("espaco", 12);
var ESPACO_BAIXO = readConfig("espacoBaixo", 18);   // um pouco mais em baixo, para não encostar no painel flutuante
var TOLERANCIA = 48;            // apps de terminal arredondam o tamanho para caber as letras
var estado = {};                // por janela: normal (tamanho antes), alvo (tamanho com espaço)
var ocupado = false;
var DEPURAR = readConfig("depurar", true);  // mensagens no journal (journalctl --user | grep doors-espaco)
function log(t) { if (DEPURAR) print("doors-espaco: " + t); }
function txt(r) { return r.x + "," + r.y + " " + r.width + "x" + r.height; }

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

function lados(g, area) {
    var meio = Math.round(ESPACO / 2);
    var esq = g.x <= area.x ? ESPACO : meio;
    var cima = g.y <= area.y ? ESPACO : meio;
    var dir = g.x + g.width >= area.x + area.width ? ESPACO : meio;
    var baixo = g.y + g.height >= area.y + area.height ? ESPACO_BAIXO : meio;
    return { x: g.x + esq, y: g.y + cima, width: g.width - esq - dir, height: g.height - cima - baixo };
}

function aplicar(w, r) {
    log("aplicar " + txt(r));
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
    log(w.resourceClass + " geo=" + txt(g) + " area=" + txt(area) + " tile=" + w.quickTileMode + " alvo=" + (s.alvo ? txt(s.alvo) : "-"));

    if (igual(g, area, 0)) {
        // Acabou de maximizar
        if (s.alvo && s.normal && !s.lado) {           // já estava "maximizada com espaço": volta ao tamanho de antes
            var volta = s.normal;
            s.alvo = null;
            aplicar(w, volta);
        } else {
            s.lado = false;
            s.alvo = comEspaco(area);
            aplicar(w, s.alvo);
        }
        return;
    }
    if (s.alvo && igual(g, s.alvo, TOLERANCIA)) return;   // é o nosso tamanho (ou quase)
    if (w.quickTileMode && w.quickTileMode !== 0) {
        // Lado a lado: encaixa com espaço, sem mexer no "tamanho de antes".
        // Se o KWin insistir em devolver o tamanho do bloco, desiste depois de 3 vezes (sem ficar em laço).
        if (s.lado && (s.vezes || 0) >= 3) return;
        s.vezes = s.lado ? (s.vezes || 0) + 1 : 1;
        s.alvo = lados(g, area);
        ocupado = true;
        w.frameGeometry = s.alvo;
        ocupado = false;
        s.lado = true;
        return;
    }
    if (s.alvo) {
        if (s.normal && igual(g, s.normal, 0)) return;  // passo intermediário do desmaximizar
        s.alvo = null;                              // a pessoa moveu ou redimensionou
        if (s.lado) { s.lado = false; return; }     // saiu do lado a lado: não guarda como "antes"
    }
    s.normal = g;
}

function ligar(w) {
    if (!w || !w.normalWindow) return;
    w.frameGeometryChanged.connect(function () { mudou(w); });
    w.maximizedChanged.connect(function () { mudou(w); });
    if (w.quickTileModeChanged) w.quickTileModeChanged.connect(function () { mudou(w); });
    mudou(w);
}

log("carregado, espaco=" + ESPACO);
workspace.windowList().forEach(ligar);
workspace.windowAdded.connect(ligar);
workspace.windowRemoved.connect(function (w) { delete estado[chave(w)]; });
