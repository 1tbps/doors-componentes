//! Doors Digitação — curso de digitação todo em português (Rust + GTK4).
//! Páginas: Lições, Teste de velocidade, Jogo, Progresso e Teclado.

mod jogo;
mod licoes;
mod motor;
mod progresso;
mod som;
mod teclado;
mod textos;

use gtk::prelude::*;
use gtk::{cairo, gdk, glib};
use licoes::LICOES;
use motor::{estrelas, Resultado, Sessao};
use progresso::Progresso;
use som::{Efeito, Musica, Sons};
use std::cell::{Cell, RefCell};
use std::rc::Rc;
use std::time::Duration;
use teclado::{Layout, Passo};

const ID: &str = "org.doors.Digitacao";
/// caracteres por linha e linhas visíveis na área do texto
const LARGURA_LINHA: usize = 52;
const LINHAS_VISIVEIS: usize = 5;
const DURACOES_TESTE: [(u64, &str); 3] = [(30, "30 segundos"), (60, "1 minuto"), (120, "2 minutos")];

struct App {
    progresso: RefCell<Progresso>,
    detectado: (Layout, bool),
    janela: RefCell<Option<gtk::ApplicationWindow>>,
    sons: Sons,
}

impl App {
    fn layout(&self) -> Layout {
        Layout::de_id(&self.progresso.borrow().layout).unwrap_or(self.detectado.0)
    }
    fn semente() -> u64 {
        glib::real_time() as u64
    }
}

fn main() -> glib::ExitCode {
    let app = gtk::Application::builder().application_id(ID).build();
    app.connect_activate(montar);
    app.run()
}

// ------------------------------------------------------------------ estilo e peças comuns

fn estilo() {
    let css = "
        .pagina-titulo { font-size: 1.5em; font-weight: bold; }
        .secao { font-weight: bold; margin-top: 8px; }
        .texto-treino { font-family: monospace; font-size: 22px; padding: 16px 24px; border-radius: 12px; line-height: 1.5;
                        background: alpha(currentColor, 0.06); }
        .numero-grande { font-size: 2.2em; font-weight: bold; }
        .estrelas { font-size: 1.6em; color: #e0a020; }
        .cartao-licao { padding: 10px 12px; border-radius: 12px; min-width: 190px; }
        .cartao-licao label.titulo { font-weight: bold; font-size: 1.05em; }
        .lateral { padding: 8px; }
        .lateral row { padding: 10px 14px; border-radius: 8px; }
        .captura { opacity: 0; min-width: 1px; min-height: 1px; }
        .dica { font-size: 1.05em; }
        .resultado { padding: 18px; border-radius: 14px; background: alpha(@theme_selected_bg_color, 0.12); }
    ";
    let p = gtk::CssProvider::new();
    #[allow(deprecated)]
    p.load_from_data(css);
    if let Some(d) = gdk::Display::default() {
        #[allow(deprecated)]
        gtk::style_context_add_provider_for_display(&d, &p, gtk::STYLE_PROVIDER_PRIORITY_APPLICATION);
    }
}

fn rotulo(texto: &str, classe: &str) -> gtk::Label {
    let l = gtk::Label::new(Some(texto));
    l.set_halign(gtk::Align::Start);
    l.set_wrap(true);
    l.set_xalign(0.0);
    if !classe.is_empty() {
        l.add_css_class(classe);
    }
    l
}

fn pagina(titulo: &str, descricao: &str) -> gtk::Box {
    let b = gtk::Box::new(gtk::Orientation::Vertical, 12);
    b.set_margin_top(24);
    b.set_margin_bottom(24);
    b.set_margin_start(28);
    b.set_margin_end(28);
    b.append(&rotulo(titulo, "pagina-titulo"));
    if !descricao.is_empty() {
        b.append(&rotulo(descricao, "dim-label"));
    }
    b
}

fn limpar(b: &gtk::Box) {
    while let Some(c) = b.first_child() {
        b.remove(&c);
    }
}

fn texto_estrelas(n: u8) -> String {
    (0..3).map(|i| if i < n { '★' } else { '☆' }).collect()
}

fn hoje() -> String {
    glib::DateTime::now_local().ok().and_then(|d| d.format("%d/%m/%Y").ok()).map(|s| s.to_string()).unwrap_or_default()
}

// ------------------------------------------------------------------ teclado na tela

/// Cores dos dedos (mínimo, anelar, médio, indicador ×2 mãos, polegar).
const CORES_DEDOS: [(f64, f64, f64); 9] = [
    (0.91, 0.55, 0.62), (0.95, 0.73, 0.45), (0.96, 0.86, 0.45), (0.55, 0.80, 0.55),
    (0.50, 0.72, 0.92), (0.96, 0.86, 0.45), (0.95, 0.73, 0.45), (0.91, 0.55, 0.62), (0.75, 0.70, 0.90),
];

fn caixa(cr: &cairo::Context, x: f64, y: f64, w: f64, h: f64, r: f64) {
    use std::f64::consts::PI;
    cr.new_sub_path();
    cr.arc(x + w - r, y + r, r, -PI / 2.0, 0.0);
    cr.arc(x + w - r, y + h - r, r, 0.0, PI / 2.0);
    cr.arc(x + r, y + h - r, r, PI / 2.0, PI);
    cr.arc(x + r, y + r, r, PI, 3.0 * PI / 2.0);
    cr.close_path();
}

fn texto_centro(cr: &cairo::Context, s: &str, cx: f64, cy: f64, tam: f64) {
    cr.select_font_face("Noto Sans", cairo::FontSlant::Normal, cairo::FontWeight::Bold);
    cr.set_font_size(tam);
    if let Ok(ext) = cr.text_extents(s) {
        cr.move_to(cx - ext.width() / 2.0 - ext.x_bearing(), cy - ext.height() / 2.0 - ext.y_bearing());
        let _ = cr.show_text(s);
    }
}

/// Desenha o teclado do layout, com as teclas de `destaque` marcadas (1, 2 na ordem).
fn desenhar_teclado(cr: &cairo::Context, w: f64, h: f64, layout: Layout, destaque: &[Passo], escuro: bool) {
    let fileiras = teclado::fileiras(layout);
    let u = (w / 15.2).min(h / 5.4);
    let x0 = (w - u * 15.0) / 2.0;
    let gap = u * 0.08;
    let deslocamento = [0.0, 1.5, 1.8, if layout == Layout::Abnt2 { 1.3 } else { 2.3 }];
    let marcada = |f: usize, c: usize| destaque.iter().position(|p| p.fileira == f && p.coluna == c);
    let fundo = if escuro { 0.20 } else { 0.93 };
    let tinta = if escuro { 0.92 } else { 0.15 };
    let tecla = |x: f64, y: f64, kw: f64, cor: Option<(f64, f64, f64)>, marca: Option<usize>, rot: &str| {
        caixa(cr, x + gap, y + gap, kw - 2.0 * gap, u - 2.0 * gap, u * 0.14);
        match (marca, cor) {
            (Some(_), _) => cr.set_source_rgb(0.18, 0.47, 0.71),
            (None, Some((r, g, b))) => {
                let m = if escuro { 0.45 } else { 0.55 };
                cr.set_source_rgb(fundo * (1.0 - m) + r * m, fundo * (1.0 - m) + g * m, fundo * (1.0 - m) + b * m)
            }
            _ => cr.set_source_rgb(fundo, fundo, fundo),
        }
        let _ = cr.fill();
        if marca.is_some() { cr.set_source_rgb(1.0, 1.0, 1.0) } else { cr.set_source_rgb(tinta, tinta, tinta) }
        texto_centro(cr, rot, x + kw / 2.0, y + u / 2.0, u * 0.36);
        if let (Some(n), true) = (marca, destaque.len() > 1) {
            cr.set_source_rgb(1.0, 0.82, 0.48);
            texto_centro(cr, &(n + 1).to_string(), x + kw - u * 0.22, y + u * 0.24, u * 0.22);
        }
    };
    for (f, linha) in fileiras.iter().enumerate() {
        let y = f as f64 * u + (h - u * 5.0) / 2.0;
        let mut x = x0 + deslocamento[f] * u;
        if f == 3 {
            // Shift esquerdo
            let precisa = destaque.iter().any(|p| p.shift && p.fileira < 4 && fileiras[p.fileira][p.coluna].dedo >= 4);
            tecla(x0, y, deslocamento[3] * u, Some(CORES_DEDOS[0]), precisa.then_some(0), "Shift");
        }
        for (c, k) in linha.iter().enumerate() {
            let rot = if k.normal.is_alphabetic() { k.normal.to_uppercase().to_string() } else { k.normal.to_string() };
            tecla(x, y, u, Some(CORES_DEDOS[k.dedo as usize]), marcada(f, c), &rot);
            x += u;
        }
        if f == 3 {
            let precisa = destaque.iter().any(|p| p.shift && p.fileira < 4 && fileiras[p.fileira][p.coluna].dedo <= 3);
            let fim = x0 + 15.0 * u;
            tecla(x, y, fim - x, Some(CORES_DEDOS[7]), precisa.then_some(0), "Shift");
        }
    }
    // barra de espaço
    let y = 4.0 * u + (h - u * 5.0) / 2.0;
    tecla(x0 + 4.0 * u, y, 6.5 * u, Some(CORES_DEDOS[8]), marcada(4, 0), "espaço");
}

fn e_escuro() -> bool {
    gtk::Settings::default().map(|s| s.is_gtk_application_prefer_dark_theme() || s.gtk_theme_name().map(|n| n.to_lowercase().contains("dark")).unwrap_or(false)).unwrap_or(false)
}

// ------------------------------------------------------------------ captura do que é digitado

/// Campo invisível que recebe o texto já composto (acentos por tecla morta, ç etc.).
fn captura(ao_digitar: impl Fn(char) + 'static) -> gtk::Text {
    let t = gtk::Text::new();
    t.add_css_class("captura");
    t.set_can_focus(true);
    let limpando = Rc::new(Cell::new(false));
    t.connect_changed(move |e| {
        if limpando.get() {
            return;
        }
        let s = e.text().to_string();
        if s.is_empty() {
            return;
        }
        limpando.set(true);
        e.set_text("");
        limpando.set(false);
        for c in s.chars() {
            ao_digitar(c);
        }
    });
    t
}

// ------------------------------------------------------------------ treino (lição ou teste)

#[derive(Clone, Copy)]
enum Modo {
    Licao(usize),
    Teste(u64),
}

/// Monta a tela de treino dentro de `area`. `voltar` é chamado pelo botão Voltar.
fn treino(app: &Rc<App>, area: &gtk::Box, modo: Modo, voltar: Rc<dyn Fn()>) {
    limpar(area);
    let layout = app.layout();
    let (titulo, texto, limite) = match modo {
        Modo::Licao(i) => (
            format!("Lição {} — {}", i + 1, LICOES[i].titulo),
            licoes::texto(i, layout, App::semente(), 110),
            None,
        ),
        Modo::Teste(seg) => (
            format!("Teste de velocidade — {}", DURACOES_TESTE.iter().find(|d| d.0 == seg).map(|d| d.1).unwrap_or("")),
            licoes::frases(layout, App::semente(), 1500),
            Some(Duration::from_secs(seg)),
        ),
    };
    let sessao = Rc::new(RefCell::new(Sessao::nova(&texto, limite)));
    let (rolagem, seguir) = {
        let p = app.progresso.borrow();
        (p.texto_modo == "rolagem", p.erro_modo == "seguir")
    };
    sessao.borrow_mut().seguir_no_erro = seguir;
    // texto em linhas fixas (não "remexe" a cada tecla); 5 linhas visíveis
    let linhas = Rc::new(motor::quebrar(&sessao.borrow().alvo, LARGURA_LINHA));
    let topo_linha = Rc::new(Cell::new(0usize));

    let topo = gtk::Box::new(gtk::Orientation::Horizontal, 12);
    let t = rotulo(&titulo, "pagina-titulo");
    t.set_hexpand(true);
    topo.append(&t);
    let recomecar = gtk::Button::with_label("Recomeçar");
    let botao_voltar = gtk::Button::with_label("Voltar");
    topo.append(&recomecar);
    topo.append(&botao_voltar);
    area.append(&topo);
    if let Modo::Licao(i) = modo {
        let novas = licoes::novas(i, layout);
        let extra = if novas.is_empty() { String::new() } else { format!("  Teclas novas: {}", novas.chars().map(|c| c.to_string()).collect::<Vec<_>>().join(" ")) };
        area.append(&rotulo(&format!("{}{}", LICOES[i].descricao, extra), "dim-label"));
    } else {
        area.append(&rotulo(if seguir { "O tempo começa na primeira tecla. Quando você erra, o erro fica marcado em vermelho e o texto segue." } else { "O tempo começa na primeira tecla. Quando você erra, o caractere fica vermelho até você digitar o certo." }, "dim-label"));
    }

    let quadro = rotulo("", "texto-treino");
    quadro.set_selectable(false);
    quadro.set_wrap(false);
    quadro.set_halign(gtk::Align::Fill);
    area.append(&quadro);

    let numeros = gtk::Box::new(gtk::Orientation::Horizontal, 36);
    let mk = |nome: &str| {
        let b = gtk::Box::new(gtk::Orientation::Vertical, 0);
        let v = rotulo("—", "numero-grande");
        b.append(&v);
        b.append(&rotulo(nome, "dim-label"));
        numeros.append(&b);
        v
    };
    let v_ppm = mk("palavras por minuto");
    let v_prec = mk("precisão");
    let v_tempo = mk(if limite.is_some() { "restante" } else { "tempo" });
    area.append(&numeros);

    let dica = rotulo("", "dica");
    area.append(&dica);

    let desenho = gtk::DrawingArea::new();
    desenho.set_content_height(250);
    desenho.set_hexpand(true);
    area.append(&desenho);

    let resultado = gtk::Box::new(gtk::Orientation::Vertical, 8);
    resultado.add_css_class("resultado");
    resultado.set_visible(false);
    area.append(&resultado);

    // desenho do teclado com a próxima tecla
    {
        let s = sessao.clone();
        desenho.set_draw_func(move |_, cr, w, h| {
            let p = s.borrow().esperado().map(|c| teclado::passos(layout, c)).unwrap_or_default();
            desenhar_teclado(cr, w as f64, h as f64, layout, &p, e_escuro());
        });
    }

    let atualizar: Rc<dyn Fn()> = {
        let (s, quadro, v_ppm, v_prec, v_tempo, dica, desenho, linhas, topo_linha) = (
            sessao.clone(), quadro.clone(), v_ppm.clone(), v_prec.clone(), v_tempo.clone(), dica.clone(), desenho.clone(),
            linhas.clone(), topo_linha.clone(),
        );
        Rc::new(move || {
            let s = s.borrow();
            // 5 linhas: "linha fixa" deixa a linha atual sempre no meio (3ª);
            // "rolagem" só move o texto quando o cursor chega perto do fim da área
            let atual = motor::linha_de(&linhas, s.pos);
            let primeira: isize = if rolagem {
                let mut t = topo_linha.get();
                if atual < t {
                    t = atual;
                }
                if atual > t + 3 {
                    t = atual - 3;
                }
                topo_linha.set(t);
                t as isize
            } else {
                atual as isize - 2
            };
            let mut m = String::new();
            for l in primeira..primeira + LINHAS_VISIVEIS as isize {
                if l > primeira {
                    m.push('\n');
                }
                let Some(&(a, b)) = (l >= 0).then(|| linhas.get(l as usize)).flatten() else {
                    m.push('\u{00a0}');
                    continue;
                };
                for k in a..b {
                    let c = s.alvo[k];
                    let txt = if c == ' ' && k == s.pos { "␣".to_string() } else { glib::markup_escape_text(&c.to_string()).to_string() };
                    if k < s.pos {
                        let cor = if s.errou[k] { "#c0393d" } else { "#2e9e5b" };
                        m.push_str(&format!("<span foreground=\"{cor}\">{txt}</span>"));
                    } else if k == s.pos && !s.terminou() {
                        let fundo = if s.errou_agora { "#c0393d" } else { "#2f78b5" };
                        m.push_str(&format!("<span background=\"{fundo}\" foreground=\"#ffffff\"><u>{txt}</u></span>"));
                    } else {
                        m.push_str(&txt);
                    }
                }
            }
            quadro.set_markup(&m);
            if s.comecou() {
                v_ppm.set_text(&format!("{:.0}", s.ppm()));
                v_prec.set_text(&format!("{:.0}%", s.precisao()));
            } else {
                v_ppm.set_text("—");
                v_prec.set_text("—");
            }
            v_tempo.set_text(&match s.restante() {
                Some(r) => format!("{:.0}s", r.ceil()),
                None => format!("{:.0}s", s.segundos()),
            });
            dica.set_text(&match s.esperado() {
                Some(' ') if !s.terminou() => "Próximo: espaço  ·  dedo polegar".to_string(),
                Some(c) if !s.terminou() => format!("Próximo: “{c}”   →   {}", teclado::dica(layout, c)),
                _ => String::new(),
            });
            desenho.queue_draw();
        })
    };

    // fim: resultado, estrelas e pontos
    let concluir: Rc<dyn Fn()> = {
        let (app, s, resultado, area) = (app.clone(), sessao.clone(), resultado.clone(), area.clone());
        let voltar = voltar.clone();
        Rc::new(move || {
            let (ppm, prec, n) = {
                let s = s.borrow();
                (s.ppm(), s.precisao(), s.pos)
            };
            limpar(&resultado);
            let mut p = app.progresso.borrow_mut();
            let (cabecalho, ganho) = match modo {
                Modo::Licao(i) => {
                    let st = estrelas(ppm, prec, LICOES[i].meta_ppm);
                    let ganho = p.registrar_licao(i, progresso::Resultado { estrelas: st, ppm: ppm.round() as u32, precisao: prec.round() as u32 }, n);
                    let msg = match st {
                        0 => "Quase lá! Para passar, a precisão precisa chegar a 90%. Vá com calma.".to_string(),
                        3 => "Excelente! Três estrelas.".to_string(),
                        _ => format!("Muito bem! Para 3 estrelas: 97% de precisão e {} palavras por minuto.", LICOES[i].meta_ppm),
                    };
                    (format!("{}  {msg}", texto_estrelas(st)), ganho)
                }
                Modo::Teste(_) => {
                    let ganho = p.registrar_teste(progresso::Teste { data: hoje(), ppm: ppm.round() as u32, precisao: prec.round() as u32 }, n);
                    let recorde = p.melhor_ppm_teste() == ppm.round() as u32;
                    (if recorde { "Novo recorde pessoal!".to_string() } else { "Teste concluído.".to_string() }, ganho)
                }
            };
            p.salvar();
            let (nivel, _, _) = p.nivel();
            drop(p);
            app.sons.tocar(Efeito::Conclusao);
            let c = rotulo(&cabecalho, "estrelas");
            resultado.append(&c);
            resultado.append(&rotulo(
                &format!("{ppm:.0} palavras por minuto  ·  {prec:.0}% de precisão  ·  +{ganho} pontos  ·  nível {nivel}"),
                "secao",
            ));
            let botoes = gtk::Box::new(gtk::Orientation::Horizontal, 10);
            let repetir = gtk::Button::with_label("Tentar de novo");
            {
                let (app, area, voltar) = (app.clone(), area.clone(), voltar.clone());
                repetir.connect_clicked(move |_| treino(&app, &area, modo, voltar.clone()));
            }
            botoes.append(&repetir);
            if let Modo::Licao(i) = modo {
                if i + 1 < LICOES.len() && app.progresso.borrow().liberada(i + 1) {
                    let prox = gtk::Button::with_label("Próxima lição →");
                    prox.add_css_class("suggested-action");
                    let (app, area, voltar) = (app.clone(), area.clone(), voltar.clone());
                    prox.connect_clicked(move |_| treino(&app, &area, Modo::Licao(i + 1), voltar.clone()));
                    botoes.append(&prox);
                }
            }
            let lista = gtk::Button::with_label("Voltar");
            let v = voltar.clone();
            lista.connect_clicked(move |_| v());
            botoes.append(&lista);
            resultado.append(&botoes);
            resultado.set_visible(true);
        })
    };

    let entrada = {
        let (s, atualizar, concluir, app_sons) = (sessao.clone(), atualizar.clone(), concluir.clone(), app.clone());
        captura(move |c| {
            if c == '\n' || c == '\r' {
                return;
            }
            let r = s.borrow_mut().digitar(c);
            match r {
                Resultado::Certo => app_sons.sons.tecla(c, true),
                Resultado::Errado => app_sons.sons.tecla(c, false),
                Resultado::Fim => {}
            }
            atualizar();
            if r == Resultado::Fim {
                concluir();
            }
        })
    };
    area.append(&entrada);
    // relógio (tempo, PPM e fim dos testes)
    {
        let (s, atualizar, concluir, area) = (sessao.clone(), atualizar.clone(), concluir.clone(), area.clone());
        let entrada = entrada.clone();
        glib::timeout_add_local(Duration::from_millis(250), move || {
            if entrada.root().is_none() || area.first_child().is_none() {
                return glib::ControlFlow::Break;
            }
            if s.borrow_mut().verificar_tempo() {
                atualizar();
                concluir();
                return glib::ControlFlow::Break;
            }
            if s.borrow().terminou() {
                return glib::ControlFlow::Break;
            }
            if s.borrow().comecou() {
                atualizar();
            }
            glib::ControlFlow::Continue
        });
    }
    // clique em qualquer lugar devolve o foco ao campo invisível
    let clique = gtk::GestureClick::new();
    {
        let e = entrada.clone();
        clique.connect_pressed(move |_, _, _, _| {
            e.grab_focus();
        });
    }
    area.add_controller(clique);
    {
        let (app, area2, voltar) = (app.clone(), area.clone(), voltar.clone());
        recomecar.connect_clicked(move |_| treino(&app, &area2, modo, voltar.clone()));
    }
    {
        let v = voltar.clone();
        botao_voltar.connect_clicked(move |_| v());
    }
    atualizar();
    entrada.grab_focus();
}

// ------------------------------------------------------------------ páginas

fn pagina_licoes(app: &Rc<App>) -> gtk::Box {
    let raiz = gtk::Box::new(gtk::Orientation::Vertical, 0);
    let mostrar_lista: Rc<RefCell<Option<Rc<dyn Fn()>>>> = Rc::new(RefCell::new(None));
    let lista: Rc<dyn Fn()> = {
        let (app, raiz, ml) = (app.clone(), raiz.clone(), mostrar_lista.clone());
        Rc::new(move || {
            limpar(&raiz);
            let p = pagina("Lições", "");
            let l = app.layout();
            p.append(&rotulo(
                &format!("Siga na ordem: cada lição libera a próxima. Teclado: {}.", l.nome()),
                "dim-label",
            ));
            let grade = gtk::FlowBox::new();
            grade.set_selection_mode(gtk::SelectionMode::None);
            grade.set_max_children_per_line(4);
            grade.set_min_children_per_line(2);
            grade.set_row_spacing(10);
            grade.set_column_spacing(10);
            grade.set_homogeneous(true);
            let prog = app.progresso.borrow().clone();
            for (i, li) in LICOES.iter().enumerate() {
                let r = prog.resultado(i);
                let liberada = prog.liberada(i);
                let caixa = gtk::Box::new(gtk::Orientation::Vertical, 4);
                let titulo = gtk::Label::new(Some(&format!("{}. {}", i + 1, li.titulo)));
                titulo.add_css_class("titulo");
                titulo.set_halign(gtk::Align::Start);
                caixa.append(&titulo);
                let est = gtk::Label::new(Some(&if liberada { texto_estrelas(r.estrelas) } else { "🔒".to_string() }));
                est.add_css_class("estrelas");
                est.set_halign(gtk::Align::Start);
                caixa.append(&est);
                let sub = if r.ppm > 0 { format!("melhor: {} ppm · {}%", r.ppm, r.precisao) } else if liberada { "ainda não feita".into() } else { "conclua a anterior".into() };
                let s = gtk::Label::new(Some(&sub));
                s.add_css_class("dim-label");
                s.set_halign(gtk::Align::Start);
                caixa.append(&s);
                let b = gtk::Button::new();
                b.add_css_class("cartao-licao");
                b.set_child(Some(&caixa));
                b.set_sensitive(liberada);
                let (app, raiz, ml) = (app.clone(), raiz.clone(), ml.clone());
                b.connect_clicked(move |_| {
                    let voltar = ml.borrow().clone().unwrap();
                    let area = gtk::Box::new(gtk::Orientation::Vertical, 12);
                    area.set_margin_top(20);
                    area.set_margin_bottom(20);
                    area.set_margin_start(24);
                    area.set_margin_end(24);
                    limpar(&raiz);
                    raiz.append(&area);
                    treino(&app, &area, Modo::Licao(i), voltar);
                });
                grade.insert(&b, -1);
            }
            p.append(&grade);
            raiz.append(&p);
        })
    };
    *mostrar_lista.borrow_mut() = Some(lista.clone());
    lista();
    raiz
}

fn pagina_teste(app: &Rc<App>) -> gtk::Box {
    let raiz = gtk::Box::new(gtk::Orientation::Vertical, 0);
    let inicio: Rc<RefCell<Option<Rc<dyn Fn()>>>> = Rc::new(RefCell::new(None));
    let mostrar: Rc<dyn Fn()> = {
        let (app, raiz, ini) = (app.clone(), raiz.clone(), inicio.clone());
        Rc::new(move || {
            limpar(&raiz);
            let p = pagina("Teste de velocidade", "Textos em português, com acentos e pontuação. Veja quantas palavras por minuto você digita.");
            let melhor = app.progresso.borrow().melhor_ppm_teste();
            if melhor > 0 {
                p.append(&rotulo(&format!("Seu recorde: {melhor} palavras por minuto."), "secao"));
            }
            let linha = gtk::Box::new(gtk::Orientation::Horizontal, 12);
            for (seg, nome) in DURACOES_TESTE {
                let b = gtk::Button::with_label(nome);
                b.set_size_request(150, 48);
                if seg == 60 {
                    b.add_css_class("suggested-action");
                }
                let (app, raiz, ini) = (app.clone(), raiz.clone(), ini.clone());
                b.connect_clicked(move |_| {
                    let voltar = ini.borrow().clone().unwrap();
                    let area = gtk::Box::new(gtk::Orientation::Vertical, 12);
                    area.set_margin_top(20);
                    area.set_margin_bottom(20);
                    area.set_margin_start(24);
                    area.set_margin_end(24);
                    limpar(&raiz);
                    raiz.append(&area);
                    treino(&app, &area, Modo::Teste(seg), voltar);
                });
                linha.append(&b);
            }
            p.append(&linha);
            raiz.append(&p);
        })
    };
    *inicio.borrow_mut() = Some(mostrar.clone());
    mostrar();
    raiz
}

// ------------------------------------------------------------------ jogo: chuva de palavras

fn pagina_jogo(app: &Rc<App>) -> gtk::Box {
    let raiz = gtk::Box::new(gtk::Orientation::Vertical, 0);
    let mostrar_lista: Rc<RefCell<Option<Rc<dyn Fn()>>>> = Rc::new(RefCell::new(None));
    let lista: Rc<dyn Fn()> = {
        let (app, raiz, ml) = (app.clone(), raiz.clone(), mostrar_lista.clone());
        Rc::new(move || {
            limpar(&raiz);
            app.sons.musica(Musica::Calma);
            let p = pagina(
                "Jogo: chuva de palavras",
                "Digite as palavras antes que cheguem ao chão. Cada fase é mais difícil que a anterior: passe com pelo menos uma vida para liberar a próxima. Dica: a barra de espaço solta a palavra que você começou.",
            );
            let grade = gtk::FlowBox::new();
            grade.set_selection_mode(gtk::SelectionMode::None);
            grade.set_max_children_per_line(4);
            grade.set_min_children_per_line(2);
            grade.set_row_spacing(10);
            grade.set_column_spacing(10);
            grade.set_homogeneous(true);
            let prog = app.progresso.borrow().clone();
            let cartoes: Vec<(Option<usize>, String, String, String, bool)> = jogo::FASES
                .iter()
                .enumerate()
                .map(|(i, f)| {
                    let liberada = prog.fase_liberada(i);
                    (
                        Some(i),
                        format!("Fase {}. {}", i + 1, f.nome),
                        if liberada { texto_estrelas(prog.fase(i)) } else { "🔒".to_string() },
                        if liberada { format!("{} · meta: {}", f.descricao, f.meta) } else { "passe a fase anterior".to_string() },
                        liberada,
                    )
                })
                .chain(std::iter::once((
                    None,
                    "Sem fim".to_string(),
                    "∞".to_string(),
                    format!("fica cada vez mais rápido · recorde: {}", prog.recorde_jogo),
                    true,
                )))
                .collect();
            for (fase, titulo, estrelas, sub, liberada) in cartoes {
                let caixa = gtk::Box::new(gtk::Orientation::Vertical, 4);
                let t = gtk::Label::new(Some(&titulo));
                t.add_css_class("titulo");
                t.set_halign(gtk::Align::Start);
                caixa.append(&t);
                let e = gtk::Label::new(Some(&estrelas));
                e.add_css_class("estrelas");
                e.set_halign(gtk::Align::Start);
                caixa.append(&e);
                let s = gtk::Label::new(Some(&sub));
                s.add_css_class("dim-label");
                s.set_halign(gtk::Align::Start);
                s.set_wrap(true);
                s.set_xalign(0.0);
                caixa.append(&s);
                let b = gtk::Button::new();
                b.add_css_class("cartao-licao");
                b.set_child(Some(&caixa));
                b.set_sensitive(liberada);
                let (app, raiz, ml) = (app.clone(), raiz.clone(), ml.clone());
                b.connect_clicked(move |_| {
                    let voltar = ml.borrow().clone().unwrap();
                    tela_jogo(&app, &raiz, fase, voltar);
                });
                grade.insert(&b, -1);
            }
            p.append(&grade);
            raiz.append(&p);
        })
    };
    *mostrar_lista.borrow_mut() = Some(lista.clone());
    lista();
    raiz
}

/// Desenha `s` letra por letra a partir de (x, y); devolve a posição x de cada letra.
fn posicoes_letras(cr: &cairo::Context, s: &[char], x: f64) -> Vec<(f64, f64)> {
    let mut v = Vec::with_capacity(s.len());
    let mut cx = x;
    for c in s {
        let adv = cr.text_extents(&c.to_string()).map(|e| e.x_advance()).unwrap_or(12.0);
        v.push((cx, adv));
        cx += adv;
    }
    v
}

fn desenhar_jogo(cr: &cairo::Context, w: f64, h: f64, j: &jogo::Partida, pausado: bool) {
    use jogo::Estado;
    // céu
    let g = cairo::LinearGradient::new(0.0, 0.0, 0.0, h);
    g.add_color_stop_rgb(0.0, 0.04, 0.07, 0.15);
    g.add_color_stop_rgb(1.0, 0.09, 0.16, 0.28);
    caixa(cr, 0.0, 0.0, w, h, 14.0);
    let _ = cr.set_source(&g);
    let _ = cr.fill();
    // estrelinhas fixas
    cr.set_source_rgba(1.0, 1.0, 1.0, 0.25);
    for k in 0..40u64 {
        let sx = ((k * 7919) % 1000) as f64 / 1000.0 * w;
        let sy = ((k * 104729) % 1000) as f64 / 1000.0 * h * 0.8;
        cr.arc(sx, sy, if k % 5 == 0 { 1.6 } else { 1.0 }, 0.0, 6.3);
        let _ = cr.fill();
    }
    // chão (fica vermelho quando uma palavra cai)
    let fc = j.flash_chao;
    cr.set_source_rgb(0.18 + 0.6 * fc, 0.47 - 0.25 * fc, 0.71 - 0.45 * fc);
    cr.rectangle(0.0, h - 8.0, w, 8.0);
    let _ = cr.fill();
    if fc > 0.0 {
        let gc = cairo::LinearGradient::new(0.0, h - 80.0, 0.0, h);
        gc.add_color_stop_rgba(0.0, 0.9, 0.2, 0.2, 0.0);
        gc.add_color_stop_rgba(1.0, 0.9, 0.2, 0.2, 0.45 * fc);
        cr.rectangle(0.0, h - 80.0, w, 80.0);
        let _ = cr.set_source(&gc);
        let _ = cr.fill();
    }

    let letras_soltas = j.fase.map(|i| matches!(jogo::FASES[i].tipo, jogo::Tipo::Letras(_))).unwrap_or(false);
    let tam = if letras_soltas { 36.0 } else { 26.0 };
    cr.select_font_face("Noto Sans", cairo::FontSlant::Normal, cairo::FontWeight::Bold);
    cr.set_font_size(tam);
    let alvo = j.alvo;
    for pal in &j.palavras {
        let s: String = pal.texto.iter().collect();
        let largura = cr.text_extents(&s).map(|e| e.x_advance()).unwrap_or(100.0);
        let mut x = 20.0 + pal.x * (w - 40.0 - largura).max(1.0);
        let y = 36.0 + pal.y * (h - 60.0);
        if pal.tremor > 0.0 {
            x += (j.tempo * 70.0).sin() * 8.0 * pal.tremor;
        }
        let e_alvo = Some(pal.id) == alvo;
        let perigo = ((pal.y - 0.65) / 0.35).clamp(0.0, 1.0);
        let alfa = pal.surgir;
        if e_alvo {
            caixa(cr, x - 10.0, y - tam * 0.95, largura + 20.0, tam * 1.35, tam * 0.45);
            cr.set_source_rgba(0.18, 0.47, 0.71, 0.55);
            let _ = cr.fill_preserve();
            cr.set_source_rgba(0.55, 0.80, 1.0, 0.9);
            cr.set_line_width(2.0);
            let _ = cr.stroke();
        } else if perigo > 0.0 {
            // brilho vermelho quando chega perto do chão
            caixa(cr, x - 8.0, y - tam * 0.9, largura + 16.0, tam * 1.25, tam * 0.4);
            cr.set_source_rgba(0.85, 0.2, 0.2, 0.25 * perigo);
            let _ = cr.fill();
        }
        let pos = posicoes_letras(cr, &pal.texto, x);
        let feitos = if e_alvo { j.digitados } else { 0 };
        for (k, c) in pal.texto.iter().enumerate() {
            let (lx, adv) = pos[k];
            let cs = c.to_string();
            cr.save().ok();
            if k < feitos {
                cr.set_source_rgba(0.45, 0.90, 0.55, alfa);
                if k + 1 == feitos && j.pop > 0.0 {
                    // a letra que acabou de ser digitada "pula"
                    let esc = 1.0 + 0.5 * j.pop;
                    cr.translate(lx + adv / 2.0, y - tam * 0.35 - 6.0 * j.pop);
                    cr.scale(esc, esc);
                    cr.move_to(-adv / 2.0, tam * 0.35);
                } else {
                    cr.move_to(lx, y);
                }
            } else {
                let (r, g, b) = if e_alvo && k == feitos { (1.0, 0.85, 0.35) } else { (0.96 - 0.05 * perigo, 0.96 - 0.5 * perigo, 0.97 - 0.55 * perigo) };
                cr.set_source_rgba(r, g, b, alfa);
                cr.move_to(lx, y);
            }
            let _ = cr.show_text(&cs);
            cr.restore().ok();
            if e_alvo && k == feitos {
                // sublinhado na próxima letra
                cr.set_source_rgba(1.0, 0.85, 0.35, 0.9);
                cr.rectangle(lx, y + 5.0, adv, 3.0);
                let _ = cr.fill();
            }
        }
    }
    // letras voando depois de um acerto
    for p in &j.particulas {
        let px = 20.0 + p.x * (w - 60.0) + 20.0;
        let py = 36.0 + p.y * (h - 60.0);
        cr.save().ok();
        cr.translate(px, py);
        cr.rotate(p.giro * (1.0 - p.vida));
        cr.set_source_rgba(0.45 + 0.5 * (1.0 - p.vida), 0.90, 0.55, p.vida.clamp(0.0, 1.0));
        cr.move_to(-tam * 0.3, tam * 0.3);
        let _ = cr.show_text(&p.c.to_string());
        cr.restore().ok();
    }
    cr.set_font_size(22.0);
    for f in &j.flutuantes {
        cr.set_source_rgba(1.0, 0.82, 0.30, f.vida.clamp(0.0, 1.0));
        cr.move_to(20.0 + f.x * (w - 100.0) + 20.0, 36.0 + f.y * (h - 60.0) - 20.0);
        let _ = cr.show_text(&f.texto);
    }
    if j.flash_erro > 0.0 {
        caixa(cr, 0.0, 0.0, w, h, 14.0);
        cr.set_source_rgba(0.75, 0.22, 0.24, 0.28 * j.flash_erro);
        let _ = cr.fill();
    }
    // textos por cima
    let painel = |cr: &cairo::Context, linhas: &[(&str, f64)], alfa: f64| {
        caixa(cr, w / 2.0 - 260.0, h / 2.0 - 90.0, 520.0, 170.0, 18.0);
        cr.set_source_rgba(0.02, 0.04, 0.09, 0.72 * alfa);
        let _ = cr.fill();
        let mut yy = h / 2.0 - 40.0;
        for (t, tam) in linhas {
            cr.set_source_rgba(0.96, 0.96, 0.97, alfa);
            texto_centro(cr, t, w / 2.0, yy, *tam);
            yy += tam * 1.5;
        }
    };
    match j.estado {
        Estado::Abertura => {
            let alfa = (1.0 - (j.tempo - 1.3).max(0.0) / 0.5).clamp(0.0, 1.0);
            match j.fase {
                Some(i) => {
                    let f = &jogo::FASES[i];
                    painel(cr, &[(&format!("Fase {}", i + 1), 34.0), (f.nome, 24.0), (&format!("{} · acerte {}", f.descricao, f.meta), 16.0)], alfa)
                }
                None => painel(cr, &[("Sem fim", 34.0), ("Até onde você chega?", 22.0)], alfa),
            }
        }
        Estado::Venceu => {
            painel(cr, &[("Fase concluída!", 34.0), (&texto_estrelas(j.estrelas()), 34.0), (&format!("{} pontos", j.pontos), 18.0)], 1.0)
        }
        Estado::Perdeu => painel(
            cr,
            &[("Fim de jogo", 34.0), (&format!("{} pontos · {} palavras", j.pontos, j.feitas), 20.0), ("Tente de novo!", 18.0)],
            1.0,
        ),
        Estado::Jogando if pausado => painel(cr, &[("Pausado", 34.0), ("Clique aqui para continuar", 18.0)], 1.0),
        Estado::Jogando => {}
    }
}

/// Tela de uma partida (uma fase ou o modo sem fim).
fn tela_jogo(app: &Rc<App>, raiz: &gtk::Box, fase: Option<usize>, voltar: Rc<dyn Fn()>) {
    limpar(raiz);
    let area = gtk::Box::new(gtk::Orientation::Vertical, 12);
    area.set_margin_top(20);
    area.set_margin_bottom(20);
    area.set_margin_start(24);
    area.set_margin_end(24);
    raiz.append(&area);
    let layout = app.layout();
    let partida = Rc::new(RefCell::new(jogo::Partida::nova(fase, layout, App::semente())));
    let pausado = Rc::new(Cell::new(false));

    let topo = gtk::Box::new(gtk::Orientation::Horizontal, 12);
    let titulo = match fase {
        Some(i) => format!("Fase {} — {}", i + 1, jogo::FASES[i].nome),
        None => "Sem fim".to_string(),
    };
    let t = rotulo(&titulo, "pagina-titulo");
    t.set_hexpand(true);
    topo.append(&t);
    let recomecar = gtk::Button::with_label("Recomeçar");
    let botao_voltar = gtk::Button::with_label("Voltar às fases");
    topo.append(&recomecar);
    topo.append(&botao_voltar);
    area.append(&topo);
    let placar = rotulo("", "secao");
    area.append(&placar);
    let desenho = gtk::DrawingArea::new();
    desenho.set_content_height(460);
    desenho.set_hexpand(true);
    area.append(&desenho);
    let resultado = gtk::Box::new(gtk::Orientation::Horizontal, 10);
    resultado.set_visible(false);
    area.append(&resultado);
    {
        let (j, pz) = (partida.clone(), pausado.clone());
        desenho.set_draw_func(move |_, cr, w, h| desenhar_jogo(cr, w as f64, h as f64, &j.borrow(), pz.get()));
    }
    let atualizar_placar = {
        let (j, placar, app) = (partida.clone(), placar.clone(), app.clone());
        move || {
            let j = j.borrow();
            let progresso = match j.meta() {
                Some(m) => format!("Palavras: {} de {}", j.feitas.min(m), m),
                None => format!("Nível {}  ·  Recorde: {}", j.nivel(), app.progresso.borrow().recorde_jogo),
            };
            let seq = if j.sequencia >= 3 { format!("   ·   Sequência ×{}", j.sequencia) } else { String::new() };
            placar.set_text(&format!(
                "Pontos: {}   ·   Vidas: {}{}   ·   {}{}",
                j.pontos,
                "♥".repeat(j.vidas as usize),
                "♡".repeat(3usize.saturating_sub(j.vidas as usize)),
                progresso,
                seq
            ));
        }
    };
    atualizar_placar();

    let tocar_eventos = {
        let app = app.clone();
        move |ev: &[jogo::Evento]| {
            use jogo::Evento as E;
            for e in ev {
                app.sons.tocar(match e {
                    E::Tecla => Efeito::Tecla,
                    E::Espaco => Efeito::Espaco,
                    E::Erro => Efeito::Erro,
                    E::Palavra => Efeito::Palavra,
                    E::Vida | E::Perdeu => Efeito::Vida,
                    E::Venceu => Efeito::Conclusao,
                });
            }
        }
    };

    // fim da partida: guarda progresso e mostra os botões
    let terminar: Rc<dyn Fn()> = {
        let (app, j, resultado, raiz, voltar) = (app.clone(), partida.clone(), resultado.clone(), raiz.clone(), voltar.clone());
        Rc::new(move || {
            let (venceu, estrelas, pontos) = {
                let j = j.borrow();
                (j.estado == jogo::Estado::Venceu, j.estrelas(), j.pontos)
            };
            {
                let mut pr = app.progresso.borrow_mut();
                match fase {
                    Some(i) if venceu => pr.registrar_fase(i, estrelas),
                    None if pontos > pr.recorde_jogo => pr.recorde_jogo = pontos,
                    _ => {}
                }
                pr.pontos += pontos as u64 / 10;
                pr.salvar();
            }
            app.sons.musica(Musica::Calma);
            limpar(&resultado);
            let de_novo = gtk::Button::with_label("Jogar de novo");
            {
                let (app, raiz, voltar) = (app.clone(), raiz.clone(), voltar.clone());
                de_novo.connect_clicked(move |_| tela_jogo(&app, &raiz, fase, voltar.clone()));
            }
            resultado.append(&de_novo);
            if let Some(i) = fase {
                if venceu && i + 1 < jogo::FASES.len() {
                    let prox = gtk::Button::with_label("Próxima fase →");
                    prox.add_css_class("suggested-action");
                    let (app, raiz, voltar) = (app.clone(), raiz.clone(), voltar.clone());
                    prox.connect_clicked(move |_| tela_jogo(&app, &raiz, Some(i + 1), voltar.clone()));
                    resultado.append(&prox);
                    prox.grab_focus();
                }
            }
            let lista = gtk::Button::with_label("Voltar às fases");
            let v = voltar.clone();
            lista.connect_clicked(move |_| v());
            resultado.append(&lista);
            resultado.set_visible(true);
        })
    };

    let entrada = {
        let (j, desenho, ap, te, terminar) = (partida.clone(), desenho.clone(), atualizar_placar.clone(), tocar_eventos.clone(), terminar.clone());
        captura(move |c| {
            let ev = j.borrow_mut().digitar(c);
            te(&ev);
            ap();
            desenho.queue_draw();
            if ev.contains(&jogo::Evento::Venceu) {
                terminar();
            }
        })
    };
    area.append(&entrada);

    // relógio da animação (~60 quadros por segundo)
    {
        let (j, desenho, ap, te, terminar, app, pz, entrada) =
            (partida.clone(), desenho.clone(), atualizar_placar.clone(), tocar_eventos.clone(), terminar.clone(), app.clone(), pausado.clone(), entrada.clone());
        let mut ultimo = std::time::Instant::now();
        glib::timeout_add_local(Duration::from_millis(16), move || {
            if desenho.root().is_none() {
                return glib::ControlFlow::Break;
            }
            let agora = std::time::Instant::now();
            let dt = agora.duration_since(ultimo).as_secs_f64().min(0.1);
            ultimo = agora;
            // pausa se a janela perde o foco, se a página do jogo some ou se o campo perde o foco
            let janela_ativa = desenho.root().and_downcast::<gtk::Window>().map(|w| w.is_active()).unwrap_or(false);
            let ativa = j.borrow().ativa();
            let pausar = ativa && (!desenho.is_mapped() || !janela_ativa || !entrada.has_focus());
            pz.set(pausar && j.borrow().estado == jogo::Estado::Jogando);
            if desenho.is_mapped() {
                app.sons.musica(if ativa { Musica::Jogo } else { Musica::Calma });
            }
            if pausar {
                desenho.queue_draw();
                return glib::ControlFlow::Continue;
            }
            let ev = j.borrow_mut().passo(dt);
            if !ev.is_empty() {
                te(&ev);
                ap();
                if ev.contains(&jogo::Evento::Perdeu) {
                    terminar();
                }
            }
            desenho.queue_draw();
            glib::ControlFlow::Continue
        });
    }
    let clique = gtk::GestureClick::new();
    {
        let e = entrada.clone();
        clique.connect_pressed(move |_, _, _, _| {
            e.grab_focus();
        });
    }
    desenho.add_controller(clique);
    {
        let (app, raiz, voltar) = (app.clone(), raiz.clone(), voltar.clone());
        recomecar.connect_clicked(move |_| tela_jogo(&app, &raiz, fase, voltar.clone()));
    }
    botao_voltar.connect_clicked(move |_| voltar());
    entrada.grab_focus();
}

fn pagina_progresso(app: &Rc<App>) -> gtk::Box {
    let p = pagina("Progresso", "");
    let pr = app.progresso.borrow();
    let (nivel, atual, prox) = pr.nivel();
    p.append(&rotulo(&format!("Nível {nivel}"), "numero-grande"));
    let barra = gtk::LevelBar::new();
    barra.set_min_value(0.0);
    barra.set_max_value(prox as f64);
    barra.set_value(atual as f64);
    barra.set_size_request(420, 14);
    barra.set_halign(gtk::Align::Start);
    p.append(&barra);
    p.append(&rotulo(&format!("{atual} de {prox} pontos para o nível {}  ·  {} pontos no total", nivel + 1, pr.pontos), "dim-label"));
    let feitas = pr.licoes.iter().filter(|r| r.estrelas > 0).count();
    p.append(&rotulo(
        &format!("Lições: {feitas} de {}  ·  Estrelas: {} de {}  ·  Recorde no jogo: {}", LICOES.len(), pr.estrelas_total(), LICOES.len() * 3, pr.recorde_jogo),
        "secao",
    ));
    p.append(&rotulo("Testes de velocidade", "secao"));
    if pr.testes.is_empty() {
        p.append(&rotulo("Nenhum teste ainda. Faça um na página “Teste de velocidade”.", "dim-label"));
    } else {
        // gráfico simples da evolução (PPM dos últimos testes)
        let dados: Vec<u32> = pr.testes.iter().map(|t| t.ppm).collect();
        let g = gtk::DrawingArea::new();
        g.set_content_height(180);
        g.set_content_width(560);
        g.set_halign(gtk::Align::Start);
        g.set_draw_func(move |_, cr, w, h| {
            let (w, h) = (w as f64, h as f64);
            let max = (*dados.iter().max().unwrap_or(&1)).max(10) as f64 * 1.15;
            cr.set_source_rgba(0.5, 0.5, 0.5, 0.25);
            for k in 0..4 {
                let y = h - 20.0 - (h - 30.0) * k as f64 / 3.0;
                cr.rectangle(30.0, y, w - 40.0, 1.0);
            }
            let _ = cr.fill();
            let n = dados.len().max(2) as f64 - 1.0;
            cr.set_source_rgb(0.18, 0.47, 0.71);
            cr.set_line_width(3.0);
            for (i, v) in dados.iter().enumerate() {
                let x = 30.0 + (w - 40.0) * i as f64 / n;
                let y = h - 20.0 - (h - 30.0) * *v as f64 / max;
                if i == 0 { cr.move_to(x, y) } else { cr.line_to(x, y) }
            }
            let _ = cr.stroke();
            for (i, v) in dados.iter().enumerate() {
                let x = 30.0 + (w - 40.0) * i as f64 / n;
                let y = h - 20.0 - (h - 30.0) * *v as f64 / max;
                cr.arc(x, y, 4.0, 0.0, 6.3);
                let _ = cr.fill();
            }
            cr.set_source_rgba(0.5, 0.5, 0.5, 0.9);
            cr.select_font_face("Noto Sans", cairo::FontSlant::Normal, cairo::FontWeight::Normal);
            cr.set_font_size(11.0);
            cr.move_to(0.0, 14.0);
            let _ = cr.show_text(&format!("{:.0} ppm", max / 1.15));
        });
        p.append(&g);
        for t in pr.testes.iter().rev().take(8) {
            p.append(&rotulo(&format!("{}  —  {} ppm, {}% de precisão", t.data, t.ppm, t.precisao), ""));
        }
    }
    p
}

fn pagina_teclado(app: &Rc<App>, ao_mudar: Rc<dyn Fn()>) -> gtk::Box {
    let p = pagina("Configurações", "");
    // sons e música: cada um liga e desliga separado, guardado para cada usuário
    p.append(&rotulo("Sons e música", "secao"));
    let interruptor = |texto: &str, ligado: bool, mudar: Box<dyn Fn(bool)>| {
        let linha = gtk::Box::new(gtk::Orientation::Horizontal, 12);
        let s = gtk::Switch::new();
        s.set_active(ligado);
        s.set_valign(gtk::Align::Center);
        s.connect_active_notify(move |s| mudar(s.is_active()));
        linha.append(&s);
        let l = rotulo(texto, "");
        l.set_valign(gtk::Align::Center);
        linha.append(&l);
        p.append(&linha);
    };
    {
        let a = app.clone();
        interruptor(
            "Sons: teclas, erros e acertos",
            a.sons.efeitos_ligados(),
            Box::new(move |sim| {
                a.sons.ligar_efeitos(sim);
                a.progresso.borrow_mut().sons_desligados = !sim;
                a.progresso.borrow().salvar();
                if sim {
                    a.sons.tocar(Efeito::Palavra);
                }
            }),
        );
    }
    {
        let a = app.clone();
        interruptor(
            "Música de fundo",
            a.sons.musica_ligada(),
            Box::new(move |sim| {
                a.sons.ligar_musica(sim);
                a.progresso.borrow_mut().musica_desligada = !sim;
                a.progresso.borrow().salvar();
            }),
        );
    }
    p.append(&rotulo("Teclado", "secao"));
    p.append(&rotulo("As lições e o teclado na tela seguem o layout do seu teclado. O Doors detecta sozinho, mas você pode escolher outro, por exemplo para treinar para o teclado do trabalho.", "dim-label"));
    let (det, achou) = app.detectado;
    let atual = app.progresso.borrow().layout.clone();
    let mut grupo: Option<gtk::CheckButton> = None;
    let desenho = gtk::DrawingArea::new();
    desenho.set_content_height(250);
    desenho.set_hexpand(true);
    let opcoes: Vec<(String, String)> = std::iter::once((
        String::new(),
        format!("Automático — {}{}", det.nome(), if achou { "" } else { " (não consegui detectar; padrão)" }),
    ))
    .chain(Layout::TODOS.iter().map(|l| (l.id().to_string(), l.nome().to_string())))
    .collect();
    for (id, nome) in opcoes {
        let b = gtk::CheckButton::with_label(&nome);
        if let Some(g) = grupo.as_ref() {
            b.set_group(Some(g));
        }
        b.set_active(atual == id);
        let (app, desenho, ao_mudar) = (app.clone(), desenho.clone(), ao_mudar.clone());
        b.connect_toggled(move |b| {
            if b.is_active() {
                app.progresso.borrow_mut().layout = id.clone();
                app.progresso.borrow().salvar();
                desenho.queue_draw();
                ao_mudar();
            }
        });
        p.append(&b);
        grupo.get_or_insert(b);
    }
    let dica = rotulo("", "dim-label");
    let atualizar_dica = {
        let (app, dica) = (app.clone(), dica.clone());
        move || {
            let l = app.layout();
            dica.set_text(&match l {
                Layout::Abnt2 => "No ABNT2 o ç tem tecla própria. Acentos: ´ ~ ^ ` antes da letra.".to_string(),
                Layout::UsIntl => "No internacional: ' + c = ç, ' + e = é, ~ + a = ã (Shift + `), ^ + o = ô (Shift + 6). Para um apóstrofo, ' e depois espaço.".to_string(),
                Layout::Us => "Sem teclas mortas: as lições usam palavras sem acento e sem ç.".to_string(),
            });
        }
    };
    atualizar_dica();
    {
        let app = app.clone();
        desenho.set_draw_func(move |_, cr, w, h| desenhar_teclado(cr, w as f64, h as f64, app.layout(), &[], e_escuro()));
    }
    let d2 = desenho.clone();
    let tick = gtk::GestureClick::new();
    tick.connect_released(move |_, _, _, _| {
        atualizar_dica();
        d2.queue_draw();
    });
    p.add_controller(tick);
    p.append(&dica);
    p.append(&desenho);
    // preferências das lições e dos testes
    let opcoes = |titulo: &str, chave: fn(&mut Progresso) -> &mut String, itens: [(&'static str, &'static str); 2]| {
        p.append(&rotulo(titulo, "secao"));
        let atual = chave(&mut app.progresso.borrow_mut()).clone();
        let mut grupo: Option<gtk::CheckButton> = None;
        for (i, (id, nome)) in itens.iter().enumerate() {
            let b = gtk::CheckButton::with_label(nome);
            if let Some(g) = grupo.as_ref() {
                b.set_group(Some(g));
            }
            // o primeiro item é o padrão (valor vazio)
            b.set_active(atual == *id || (i == 0 && atual.is_empty()));
            let app = app.clone();
            let id = id.to_string();
            b.connect_toggled(move |b| {
                if b.is_active() {
                    *chave(&mut app.progresso.borrow_mut()) = id.clone();
                    app.progresso.borrow().salvar();
                }
            });
            p.append(&b);
            grupo.get_or_insert(b);
        }
    };
    opcoes(
        "Texto das lições",
        |p| &mut p.texto_modo,
        [("fixa", "Linha fixa: a linha que você está digitando fica sempre no meio"), ("rolagem", "Rolagem: o texto sobe quando você chega ao fim da área")],
    );
    opcoes(
        "Quando errar",
        |p| &mut p.erro_modo,
        [("parar", "Parar no erro: o caractere fica vermelho até você digitar o certo"), ("seguir", "Seguir no erro: o erro fica marcado em vermelho e o texto continua")],
    );
    p
}

// ------------------------------------------------------------------ janela

fn montar(gapp: &gtk::Application) {
    estilo();
    let progresso = Progresso::carregar();
    let sons = Sons::novo(!progresso.sons_desligados, !progresso.musica_desligada);
    let app = Rc::new(App { progresso: RefCell::new(progresso), detectado: teclado::detectar(), janela: RefCell::new(None), sons });
    let janela = gtk::ApplicationWindow::builder()
        .application(gapp)
        .title("Doors Digitação")
        .icon_name("org.doors.Digitacao")
        .default_width(1100)
        .default_height(760)
        .build();
    *app.janela.borrow_mut() = Some(janela.clone());

    let pilha = gtk::Stack::new();
    pilha.set_transition_type(gtk::StackTransitionType::Crossfade);
    pilha.set_hexpand(true);
    pilha.set_vexpand(true);

    // páginas que dependem do progresso/layout são refeitas ao serem abertas
    let fazer: Rc<dyn Fn(&str) -> gtk::Box> = {
        let app = app.clone();
        let pilha2 = pilha.clone();
        Rc::new(move |id: &str| -> gtk::Box {
            let refazer_tudo: Rc<dyn Fn()> = {
                let pilha3 = pilha2.clone();
                Rc::new(move || {
                    // muda o layout: refaz lições, teste e jogo na próxima visita
                    for id in ["licoes", "teste", "jogo"] {
                        if let Some(c) = pilha3.child_by_name(id) {
                            if let Some(r) = c.downcast_ref::<gtk::ScrolledWindow>() {
                                r.set_child(None::<&gtk::Widget>);
                            }
                        }
                    }
                })
            };
            match id {
                "licoes" => pagina_licoes(&app),
                "teste" => pagina_teste(&app),
                "jogo" => pagina_jogo(&app),
                "progresso" => pagina_progresso(&app),
                _ => pagina_teclado(&app, refazer_tudo),
            }
        })
    };
    for (id, nome) in [("licoes", "Lições"), ("teste", "Teste de velocidade"), ("jogo", "Jogo"), ("progresso", "Progresso"), ("teclado", "Configurações")] {
        let rolagem = gtk::ScrolledWindow::new();
        rolagem.set_hscrollbar_policy(gtk::PolicyType::Never);
        rolagem.set_child(Some(&fazer(id)));
        pilha.add_titled(&rolagem, Some(id), nome);
    }
    {
        let fazer = fazer.clone();
        pilha.connect_visible_child_name_notify(move |s| {
            let Some(nome) = s.visible_child_name() else { return };
            let Some(filho) = s.visible_child() else { return };
            let Some(r) = filho.downcast_ref::<gtk::ScrolledWindow>() else { return };
            // Progresso sempre atualizado; as outras só se foram limpas (troca de layout)
            if nome == "progresso" || r.child().is_none() {
                r.set_child(Some(&fazer(nome.as_str())));
            }
        });
    }

    let lateral = gtk::StackSidebar::new();
    lateral.set_stack(&pilha);
    lateral.set_size_request(200, -1);
    lateral.add_css_class("lateral");
    lateral.set_vexpand(true);
    let topo = gtk::Box::new(gtk::Orientation::Horizontal, 10);
    topo.set_margin_top(16);
    topo.set_margin_bottom(8);
    topo.set_margin_start(16);
    topo.set_margin_end(16);
    let logo = gtk::Image::from_icon_name("org.doors.Digitacao");
    logo.set_pixel_size(40);
    let tx = gtk::Box::new(gtk::Orientation::Vertical, 0);
    tx.append(&rotulo("Digitação", "secao"));
    tx.append(&rotulo("Doors OS", "dim-label"));
    topo.append(&logo);
    topo.append(&tx);
    let coluna = gtk::Box::new(gtk::Orientation::Vertical, 0);
    coluna.append(&topo);
    coluna.append(&lateral);

    let raiz = gtk::Box::new(gtk::Orientation::Horizontal, 0);
    raiz.append(&coluna);
    raiz.append(&gtk::Separator::new(gtk::Orientation::Vertical));
    raiz.append(&pilha);
    janela.set_child(Some(&raiz));
    {
        // música só com a janela em primeiro plano
        let app = app.clone();
        janela.connect_is_active_notify(move |j| app.sons.janela_ativa(j.is_active()));
    }
    app.sons.musica(Musica::Calma);
    janela.present();
}
