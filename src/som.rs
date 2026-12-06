//! Sons das teclas, do erro e dos acertos, e música de fundo.
//!
//! Efeitos (WAV): tocados por pw-play, paplay ou aplay, um processo por som.
//! Música (OGG, em loop): GtkMediaFile (GStreamer, libgtk-4-media-gstreamer).
//! Se faltar algo, o programa segue em silêncio.
//! Os arquivos ficam em /usr/share/doors-digitacao/sons (gerados por
//! sons/gerar-sons.py, domínio público).

use gtk::prelude::*;
use std::cell::{Cell, RefCell};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Efeito {
    /// tecla certa (letras, números, pontuação)
    Tecla,
    /// barra de espaço
    Espaco,
    /// tecla errada
    Erro,
    /// palavra completa no jogo
    Palavra,
    /// perdeu uma vida no jogo
    Vida,
    /// lição ou teste concluído
    Conclusao,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Musica {
    /// lições, testes e o resto do programa
    Calma,
    /// durante o jogo
    Jogo,
}

/// Programa que toca os efeitos: cada som é um processo curto (pw-play no
/// PipeWire, paplay no PulseAudio ou aplay no ALSA). Assim nenhum toque se
/// perde e um não corta o outro, mesmo digitando rápido.
fn achar_tocador() -> Option<(PathBuf, &'static [&'static str])> {
    let caminhos: Vec<PathBuf> = std::env::var_os("PATH")
        .map(|p| std::env::split_paths(&p).collect())
        .unwrap_or_else(|| vec![PathBuf::from("/usr/bin")]);
    let opcoes: [(&str, &'static [&'static str]); 3] = [("pw-play", &[]), ("paplay", &[]), ("aplay", &["-q"])];
    for (nome, args) in opcoes {
        if let Some(p) = caminhos.iter().map(|d| d.join(nome)).find(|p| p.is_file()) {
            return Some((p, args));
        }
    }
    None
}

/// quantos sons estão tocando agora (limite para não acumular processos)
static TOCANDO: AtomicUsize = AtomicUsize::new(0);

fn tocar_arquivo(tocador: &(PathBuf, &'static [&'static str]), arquivo: &Path) {
    if TOCANDO.load(Ordering::Relaxed) >= 32 {
        return;
    }
    let filho = Command::new(&tocador.0)
        .args(tocador.1)
        .arg(arquivo)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn();
    if let Ok(mut filho) = filho {
        TOCANDO.fetch_add(1, Ordering::Relaxed);
        // espera o processo acabar numa thread (sem processos zumbis)
        std::thread::spawn(move || {
            let _ = filho.wait();
            TOCANDO.fetch_sub(1, Ordering::Relaxed);
        });
    }
}

pub struct Sons {
    pasta: Option<PathBuf>,
    tocador: Option<(PathBuf, &'static [&'static str])>,
    /// variações do som da tecla, em rodízio
    proxima_tecla: Cell<usize>,
    musicas: RefCell<Vec<(Musica, gtk::MediaFile)>>,
    efeitos_ligados: Cell<bool>,
    musica_ligada: Cell<bool>,
    /// música que deveria estar tocando agora
    atual: Cell<Musica>,
    /// a janela está em primeiro plano (sem foco, a música pausa)
    ativo: Cell<bool>,
}

/// Onde estão os sons: variável DOORS_DIGITACAO_SONS, pasta instalada ou data/sons ao lado do código.
fn achar_pasta() -> Option<PathBuf> {
    let mut candidatas: Vec<PathBuf> = Vec::new();
    if let Some(p) = std::env::var_os("DOORS_DIGITACAO_SONS") {
        candidatas.push(PathBuf::from(p));
    }
    candidatas.push(PathBuf::from("/usr/share/doors-digitacao/sons"));
    if let Ok(exe) = std::env::current_exe() {
        // desenvolvimento: target/release/doors-digitacao -> ../../data/sons
        if let Some(raiz) = exe.parent().and_then(|p| p.parent()).and_then(|p| p.parent()) {
            candidatas.push(raiz.join("data").join("sons"));
        }
    }
    candidatas.into_iter().find(|p| p.join("tecla1.wav").is_file())
}

impl Sons {
    pub fn novo(efeitos_ligados: bool, musica_ligada: bool) -> Sons {
        Sons {
            pasta: achar_pasta(),
            tocador: achar_tocador(),
            proxima_tecla: Cell::new(0),
            musicas: RefCell::new(Vec::new()),
            efeitos_ligados: Cell::new(efeitos_ligados),
            musica_ligada: Cell::new(musica_ligada),
            atual: Cell::new(Musica::Calma),
            ativo: Cell::new(true),
        }
    }

    pub fn efeitos_ligados(&self) -> bool {
        self.efeitos_ligados.get()
    }

    pub fn musica_ligada(&self) -> bool {
        self.musica_ligada.get()
    }

    pub fn ligar_efeitos(&self, sim: bool) {
        self.efeitos_ligados.set(sim);
    }

    pub fn ligar_musica(&self, sim: bool) {
        self.musica_ligada.set(sim);
        self.aplicar_musica();
    }

    pub fn tocar(&self, e: Efeito) {
        if !self.efeitos_ligados.get() {
            return;
        }
        let (Some(pasta), Some(tocador)) = (self.pasta.as_deref(), self.tocador.as_ref()) else { return };
        let nome = match e {
            Efeito::Tecla => {
                let k = self.proxima_tecla.get();
                self.proxima_tecla.set((k + 1) % 6);
                ["tecla1", "tecla2", "tecla3", "tecla4", "tecla5", "tecla6"][k]
            }
            Efeito::Espaco => "espaco",
            Efeito::Erro => "erro",
            Efeito::Palavra => "palavra",
            Efeito::Vida => "vida",
            Efeito::Conclusao => "conclusao",
        };
        tocar_arquivo(tocador, &pasta.join(format!("{nome}.wav")));
    }

    /// Som de uma tecla digitada: espaço tem som próprio.
    pub fn tecla(&self, c: char, certo: bool) {
        self.tocar(match (certo, c) {
            (false, _) => Efeito::Erro,
            (true, ' ') => Efeito::Espaco,
            _ => Efeito::Tecla,
        });
    }

    /// Escolhe a música de fundo (troca na hora, se a música estiver ligada).
    pub fn musica(&self, m: Musica) {
        if self.atual.get() != m {
            self.atual.set(m);
            self.aplicar_musica();
        }
    }

    /// Janela ganhou ou perdeu o foco.
    pub fn janela_ativa(&self, sim: bool) {
        self.ativo.set(sim);
        self.aplicar_musica();
    }

    fn arquivo_musica(&self, m: Musica) -> Option<gtk::MediaFile> {
        if let Some((_, f)) = self.musicas.borrow().iter().find(|(k, _)| *k == m) {
            return Some(f.clone());
        }
        let pasta = self.pasta.as_deref()?;
        let nome = match m {
            Musica::Calma => "musica-calma.ogg",
            Musica::Jogo => "musica-jogo.ogg",
        };
        let f = gtk::MediaFile::for_filename(pasta.join(nome));
        f.set_loop(true);
        f.set_volume(match m {
            Musica::Calma => 0.35,
            Musica::Jogo => 0.45,
        });
        self.musicas.borrow_mut().push((m, f.clone()));
        Some(f)
    }

    /// Toca só a música atual (se ligada e com a janela em foco) e pausa as outras.
    fn aplicar_musica(&self) {
        let tocar = self.musica_ligada.get() && self.ativo.get();
        let atual = self.atual.get();
        for (m, f) in self.musicas.borrow().iter() {
            if *m != atual || !tocar {
                f.pause();
            }
        }
        if tocar {
            if let Some(f) = self.arquivo_musica(atual) {
                if f.error().is_none() {
                    // set_playing espera o arquivo ficar pronto (play() sozinho seria ignorado)
                    f.set_playing(true);
                }
            }
        }
    }
}
