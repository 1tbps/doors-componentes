// Alpendre OS: cada programa volta na posição e no tamanho em que estava, inclusive depois do logoff.
//
// No Wayland o programa não sabe nem escolhe onde a janela dele fica: só o KWin pode guardar isso.
// O KWin 6.7 já tem a parte dele (protocolo xdg-session-management-v1), mas o Qt 6.11 ainda fala a
// versão antiga do protocolo (xx-session-management-v1) e nenhum programa é atendido. Quando os
// programas passarem a usar o protocolo novo, este script pode sair.
//
// Quem reabre os programas na entrada é o Plasma; aqui só devolvemos cada janela ao lugar dela.
// É em QML, e não em JavaScript como o alpendre-espaco-janelas, porque só assim dá para gravar em disco.
// Arquivo: ~/.local/state/alpendre-janelas.ini (o título da janela vai embaralhado, não legível).
import QtQuick
import QtCore
import org.kde.kwin as KWinComponents

Item {
    id: root

    readonly property int esperaGravar: 800       // ms parado antes de gravar
    readonly property int tempoEntrada: 90000     // até aqui é "entrada na sessão": o Plasma está reabrindo tudo
    readonly property int tempoAbertura: 8000     // janelas que o programa abre junto com a primeira
    readonly property int maxPorPrograma: 12
    readonly property int maxTotal: 300
    readonly property int maxDias: 180

    readonly property double inicio: Date.now()
    property var lugares: []                      // o que vai para o disco
    property var abertas: ({})                    // internalId -> { w, lugar, desde, ate, maximizar }

    Settings {
        id: arquivo
        location: StandardPaths.writableLocation(StandardPaths.GenericStateLocation) + "/alpendre-janelas.ini"
        property string lugares: "[]"
    }

    Timer { id: gravarDepois; interval: root.esperaGravar; onTriggered: root.anotarTodas() }

    // ---- Utilidades
    function copia(r) { return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; }
    function igual(a, b, tol) {
        return Math.abs(a.x - b.x) <= tol && Math.abs(a.y - b.y) <= tol
            && Math.abs(a.w - b.w) <= tol && Math.abs(a.h - b.h) <= tol;
    }
    function resumo(texto) {     // o título pode ter nome de documento ou de site: guarda só um número
        let h = 5381;
        for (let i = 0; i < texto.length; i++) h = ((h * 33) ^ texto.charCodeAt(i)) >>> 0;
        return h;
    }
    function programa(w) { return String(w.desktopFileName || w.resourceClass); }
    function serve(w) {
        return w && w.normalWindow && !w.transient && !w.skipTaskbar && w.moveable && programa(w) !== ""
            && ["plasmashell", "krunner", "ksmserver-logout-greeter", "xwaylandvideobridge"].indexOf(String(w.resourceClass)) < 0;
    }
    // Notebook com e sem o monitor de fora: cada conjunto de telas tem os seus lugares
    function telas() {
        return KWinComponents.Workspace.screens.map(t => { const r = copia(t.geometry); return r.x + "," + r.y + "," + r.w + "," + r.h; }).sort().join(" ");
    }
    function areaUtil(w) { return copia(KWinComponents.Workspace.clientArea(KWinComponents.Workspace.MaximizeArea, w)); }

    // Maximizada de verdade, ou "maximizada com espaço em volta" (script alpendre-espaco-janelas)
    function ehMaximizada(w, g) {
        if (w.maximizeMode === 3) return true;
        if (w.tile) return false;
        const a = areaUtil(w);
        const esq = g.x - a.x, cima = g.y - a.y;
        const dir = a.x + a.w - g.x - g.w, baixo = a.y + a.h - g.y - g.h;
        return esq >= 0 && esq <= 30 && cima >= 0 && cima <= 30 && dir >= 0 && dir <= 60 && baixo >= 0 && baixo <= 60;
    }

    // O lugar ainda existe? (monitor desligado, resolução menor...) Devolve o retângulo ajustado, ou null.
    function cabe(r) {
        const telas = KWinComponents.Workspace.screens;
        for (let i = 0; i < telas.length; i++) {
            const t = telas[i].geometry;
            const cx = r.x + r.w / 2, cy = r.y + 15;       // o meio da barra de título precisa aparecer
            if (cx < t.x || cx >= t.x + t.width || cy < t.y || cy >= t.y + t.height) continue;
            const a = copia(KWinComponents.Workspace.clientArea(KWinComponents.Workspace.MaximizeArea, telas[i],
                                                                KWinComponents.Workspace.currentDesktop));
            return { x: r.x, y: Math.max(r.y, a.y), w: Math.min(r.w, a.w), h: Math.min(r.h, a.h) };
        }
        return null;
    }

    // ---- Guardar
    function anotar(j) {
        const w = j.w;
        if (Date.now() < j.ate || w.fullScreen || w.minimized || w.move || w.resize) return;
        const g = copia(w.frameGeometry);
        if (g.w < 50 || g.h < 30) return;
        let l = j.lugar;
        if (l.g && l.telas !== telas()) {                  // mudaram os monitores: o lugar antigo fica para quando voltarem
            l = j.lugar = Object.assign({}, l, { normal: null, uso: Date.now() });
            lugares.push(l);
        }
        l.telas = telas();
        l.g = g;
        l.max = ehMaximizada(w, g);
        if (!l.max && !w.tile) l.normal = g;               // tamanho para onde o botão de restaurar volta
        l.titulo = resumo(String(w.caption));
        l.area = w.onAllDesktops || !w.desktops.length ? "" : String(w.desktops[0].id);
    }
    function anotarTodas() {
        for (const k in abertas) anotar(abertas[k]);
        gravar();
    }
    function gravar() {
        const limite = Date.now() - maxDias * 86400000;
        const emUso = Object.keys(abertas).map(k => abertas[k].lugar);
        const quantos = {};
        lugares = lugares.slice().sort((a, b) => b.uso - a.uso).filter((l, i) => {
            if (emUso.indexOf(l) >= 0) return true;
            const q = l.app + " " + l.telas;
            quantos[q] = (quantos[q] || 0) + 1;
            return l.g && l.uso > limite && i < maxTotal && quantos[q] <= maxPorPrograma;
        });
        const texto = JSON.stringify(lugares.filter(l => l.g));
        if (texto === arquivo.lugares) return;
        arquivo.lugares = texto;
        arquivo.sync();
    }

    // ---- Devolver
    function livres(app) {
        const emUso = Object.keys(abertas).map(k => abertas[k].lugar);
        const l = lugares.filter(l => l.g && l.app === app && emUso.indexOf(l) < 0).sort((a, b) => b.uso - a.uso);
        const daqui = l.filter(x => x.telas === telas());
        return daqui.length ? daqui : l;
    }
    function escolher(w) {
        const l = livres(programa(w));
        const g = copia(w.frameGeometry), t = resumo(String(w.caption));
        // 1) mesmo título; 2) o próprio programa já se pôs no lugar (Chrome e outros em X11); 3) a última fechada
        const ali = x => igual(x.g, g, 3);
        return l.find(x => x.titulo === t && ali(x)) || l.find(x => x.titulo === t) || l.find(ali) || l[0] || null;
    }
    function devolver(j) {
        const w = j.w, l = j.lugar;
        if (w.fullScreen || w.maximizeMode === 3) return;
        const alvo = cabe(l.max ? (l.normal || { x: l.g.x + l.g.w * 0.15, y: l.g.y + l.g.h * 0.15, w: l.g.w * 0.7, h: l.g.h * 0.7 }) : l.g);
        if (!alvo) return;
        j.ate = Date.now() + 1500;                         // não anota as posições do meio do caminho
        if (Date.now() - inicio < tempoEntrada && l.area) {
            const d = KWinComponents.Workspace.desktops.find(x => String(x.id) === l.area);
            if (d) w.desktops = [d];
        }
        const atual = copia(w.frameGeometry);
        const novo = w.resizeable ? alvo : { x: alvo.x, y: alvo.y, w: atual.w, h: atual.h };
        if (!igual(atual, l.max ? l.g : novo, 1))
            w.frameGeometry = Qt.rect(novo.x, novo.y, novo.w, novo.h);
        else if (l.max)
            return;
        // Maximiza só depois que o programa chegou ao tamanho normal, para o botão de restaurar voltar a ele
        // (e para o alpendre-espaco-janelas pôr o espaço em volta)
        if (l.max && w.maximizable) depois(350, () => { if (abertas[String(w.internalId)] === j) w.setMaximize(true, true); });
        depois(1600, () => gravarDepois.restart());
    }
    Component { id: relogio; Timer { running: true } }
    function depois(ms, fn) {
        const t = relogio.createObject(root, { interval: ms });
        t.triggered.connect(() => { fn(); t.destroy(); });
    }

    // Só mexe nas janelas da entrada e na abertura do programa. Uma janela a mais, aberta depois (Ctrl+N,
    // aba arrastada para fora), fica onde o programa ou o KWin puser.
    function hora(app) {
        const agora = Date.now();
        if (agora - inicio < tempoEntrada) return true;
        for (const k in abertas)
            if (abertas[k].lugar.app === app && agora - abertas[k].desde > tempoAbertura) return false;
        return true;
    }

    function abriu(w, jaEstava) {
        if (!serve(w)) return;
        const k = String(w.internalId), app = programa(w);
        if (abertas[k]) return;
        const mexer = !jaEstava && !w.move && hora(app);
        let lugar = mexer || jaEstava ? escolher(w) : null;
        const j = { w: w, lugar: lugar, desde: Date.now(), ate: 0 };
        if (lugar) {
            lugar.uso = Date.now();
        } else {
            j.lugar = { app: app, titulo: 0, telas: "", g: null, normal: null, max: false, area: "", uso: Date.now() };
            lugares.push(j.lugar);
        }
        abertas[k] = j;
        w.frameGeometryChanged.connect(() => gravarDepois.restart());
        w.desktopsChanged.connect(() => gravarDepois.restart());
        w.captionChanged.connect(() => titulo(j));
        if (lugar && mexer) devolver(j);
        gravarDepois.restart();
    }
    // Várias janelas do mesmo programa, e o título só chegou depois: troca pelo lugar certo
    function titulo(j) {
        gravarDepois.restart();
        if (Date.now() - j.desde > 3000 || !j.lugar.g || abertas[String(j.w.internalId)] !== j) return;
        const t = resumo(String(j.w.caption));
        if (j.lugar.titulo === t) return;
        const certo = livres(j.lugar.app).find(x => x.titulo === t);
        if (!certo || !hora(j.lugar.app)) return;
        certo.uso = Date.now();
        j.lugar = certo;
        devolver(j);
    }
    function fechou(w) {
        const k = String(w.internalId), j = abertas[k];
        if (!j) return;
        j.lugar.uso = Date.now();
        delete abertas[k];
        gravarDepois.restart();
    }

    Connections {
        target: KWinComponents.Workspace
        function onWindowAdded(w) { root.abriu(w, false); }
        function onWindowRemoved(w) { root.fechou(w); }
    }
    Component.onCompleted: {
        try { lugares = JSON.parse(arquivo.lugares).filter(l => l && l.app && l.g); } catch (e) { lugares = []; }
        KWinComponents.Workspace.stackingOrder.forEach(w => abriu(w, true));
    }
    Component.onDestruction: gravar()
}
