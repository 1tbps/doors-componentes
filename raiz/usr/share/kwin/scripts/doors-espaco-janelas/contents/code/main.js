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
var estado = {};                // por janela: normal (tamanho antes), maximizada, lado a lado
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
    var s = estado[k] || (estado[k] = { normal: null, maximizada: false, lado: false, vezes: 0 });
    var g = copia(w.frameGeometry);
    var area = workspace.clientArea(KWin.MaximizeArea, w);
    log(w.resourceClass + " geo=" + txt(g) + " area=" + txt(area) + " tile=" + w.quickTileMode
        + " max=" + s.maximizada + " normal=" + (s.normal ? txt(s.normal) : "-"));

    if (igual(g, area, 0)) {
        // O KWin acabou de maximizar (botão, duplo clique, Meta+cima, arrastar para cima)
        s.lado = false;
        if (s.maximizada && s.normal) {
            // Já estava "maximizada com espaço": o mesmo botão restaura o tamanho de antes
            s.maximizada = false;
            aplicar(w, s.normal);
        } else {
            s.maximizada = true;
            aplicar(w, comEspaco(area));
        }
        return;
    }
    if (w.quickTileMode && w.quickTileMode !== 0) {
        // Lado a lado: encaixa com espaço. Se o KWin insistir no tamanho do bloco,
        // desiste depois de 3 vezes (sem ficar em laço).
        var alvo = lados(g, area);
        if (igual(g, alvo, TOLERANCIA)) return;
        if (s.lado && s.vezes >= 3) return;
        s.vezes = s.lado ? s.vezes + 1 : 1;
        s.lado = true;
        s.maximizada = false;
        ocupado = true;
        w.frameGeometry = alvo;
        ocupado = false;
        return;
    }
    // Enquanto está maximizada com espaço ou lado a lado, os passos intermediários
    // não contam como "tamanho de antes". Só a pessoa arrastando/redimensionando muda isso.
    if (s.lado) { s.lado = false; s.vezes = 0; }   // saiu do lado a lado (ex.: Meta+baixo)
    if (s.maximizada) return;
    s.normal = g;
}

function soltou(w) {
    // A pessoa terminou de arrastar ou redimensionar: o tamanho atual vira o "normal"
    var s = estado[chave(w)];
    if (!s || ignorar(w)) return;
    if (w.quickTileMode && w.quickTileMode !== 0) return;
    s.maximizada = false;
    s.lado = false;
    s.normal = copia(w.frameGeometry);
    log("soltou " + txt(s.normal));
}

function ligar(w) {
    if (!w || !w.normalWindow) return;
    w.frameGeometryChanged.connect(function () { mudou(w); });
    w.maximizedChanged.connect(function () { mudou(w); });
    if (w.quickTileModeChanged) w.quickTileModeChanged.connect(function () { mudou(w); });
    if (w.interactiveMoveResizeFinished) w.interactiveMoveResizeFinished.connect(function () { soltou(w); });
    mudou(w);
}

log("carregado, espaco=" + ESPACO);
workspace.windowList().forEach(ligar);
workspace.windowAdded.connect(ligar);
workspace.windowRemoved.connect(function (w) { delete estado[chave(w)]; });
