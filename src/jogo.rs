//! Jogo "Chuva de palavras": fases com dificuldade crescente e modo sem fim.
//! Só a lógica (testável); o desenho fica em main.rs.

use crate::licoes::Sorteio;
use crate::teclado::{self, Layout};
use crate::textos;

#[derive(Clone, Copy, Debug)]
pub enum Tipo {
    /// letras soltas deste conjunto
    Letras(&'static str),
    /// palavras do banco: tamanho mínimo e máximo, com acento/ç ou não, com maiúscula ou não
    Palavras { min: usize, max: usize, acentos: Acentos, maiusculas: bool },
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Acentos {
    Sem,
    Com,
    Tanto,
}

pub struct Fase {
    pub nome: &'static str,
    pub descricao: &'static str,
    pub tipo: Tipo,
    /// fração da altura por segundo
    pub velocidade: f64,
    /// segundos entre uma palavra e outra
    pub intervalo: f64,
    /// no máximo quantas ao mesmo tempo
    pub max_tela: usize,
    /// quantas acertar para passar
    pub meta: u32,
}

pub const FASES: &[Fase] = &[
    Fase { nome: "Aquecimento", descricao: "Letras da fileira do meio", tipo: Tipo::Letras("asdfghjklç"), velocidade: 0.055, intervalo: 2.0, max_tela: 3, meta: 15 },
    Fase { nome: "Alfabeto", descricao: "Todas as letras", tipo: Tipo::Letras("abcdefghijklmnopqrstuvwxyz"), velocidade: 0.065, intervalo: 1.7, max_tela: 4, meta: 20 },
    Fase { nome: "Primeiras palavras", descricao: "Palavras de 2 a 4 letras", tipo: Tipo::Palavras { min: 2, max: 4, acentos: Acentos::Sem, maiusculas: false }, velocidade: 0.050, intervalo: 2.6, max_tela: 3, meta: 12 },
    Fase { nome: "Palavras médias", descricao: "Palavras de 4 a 6 letras", tipo: Tipo::Palavras { min: 4, max: 6, acentos: Acentos::Sem, maiusculas: false }, velocidade: 0.050, intervalo: 2.6, max_tela: 4, meta: 15 },
    Fase { nome: "Acelerando", descricao: "Mais rápido, palavras de 3 a 6 letras", tipo: Tipo::Palavras { min: 3, max: 6, acentos: Acentos::Sem, maiusculas: false }, velocidade: 0.070, intervalo: 2.0, max_tela: 5, meta: 18 },
    Fase { nome: "Acentos e ç", descricao: "Palavras com acento e cedilha", tipo: Tipo::Palavras { min: 2, max: 9, acentos: Acentos::Com, maiusculas: false }, velocidade: 0.050, intervalo: 2.8, max_tela: 4, meta: 15 },
    Fase { nome: "Palavras longas", descricao: "Palavras de 7 letras ou mais", tipo: Tipo::Palavras { min: 7, max: 30, acentos: Acentos::Tanto, maiusculas: false }, velocidade: 0.045, intervalo: 3.2, max_tela: 4, meta: 12 },
    Fase { nome: "Maiúsculas", descricao: "Palavras começando com maiúscula (Shift)", tipo: Tipo::Palavras { min: 3, max: 8, acentos: Acentos::Tanto, maiusculas: true }, velocidade: 0.055, intervalo: 2.5, max_tela: 4, meta: 15 },
    Fase { nome: "Tempestade", descricao: "Muitas palavras ao mesmo tempo", tipo: Tipo::Palavras { min: 3, max: 8, acentos: Acentos::Tanto, maiusculas: false }, velocidade: 0.075, intervalo: 1.4, max_tela: 7, meta: 25 },
    Fase { nome: "Mestre", descricao: "Tudo junto, bem rápido", tipo: Tipo::Palavras { min: 3, max: 30, acentos: Acentos::Tanto, maiusculas: true }, velocidade: 0.090, intervalo: 1.5, max_tela: 7, meta: 30 },
];

/// O que aconteceu (para tocar o som certo).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Evento {
    Tecla,
    Espaco,
    Erro,
    Palavra,
    Vida,
    Venceu,
    Perdeu,
}

pub struct Caindo {
    pub id: u64,
    pub texto: Vec<char>,
    /// 0..1 (posição horizontal) e 0..1 (altura: 1 = chão)
    pub x: f64,
    pub y: f64,
    /// treme depois de um erro (1 -> 0)
    pub tremor: f64,
    /// anima a entrada (0 -> 1)
    pub surgir: f64,
}

pub struct Particula {
    pub c: char,
    pub x: f64,
    pub y: f64,
    pub vx: f64,
    pub vy: f64,
    pub giro: f64,
    /// 1 -> 0
    pub vida: f64,
}

pub struct Flutuante {
    pub texto: String,
    pub x: f64,
    pub y: f64,
    pub vida: f64,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Estado {
    /// mostrando o nome da fase
    Abertura,
    Jogando,
    Venceu,
    Perdeu,
}

pub struct Partida {
    /// None = modo sem fim
    pub fase: Option<usize>,
    pub estado: Estado,
    pub palavras: Vec<Caindo>,
    /// palavra que está sendo digitada e quantas letras já foram
    pub alvo: Option<u64>,
    pub digitados: usize,
    pub pontos: u32,
    pub vidas: u32,
    pub feitas: u32,
    pub sequencia: u32,
    pub tempo: f64,
    pub prox: f64,
    /// animações (1 -> 0)
    pub pop: f64,
    pub flash_erro: f64,
    pub flash_chao: f64,
    pub particulas: Vec<Particula>,
    pub flutuantes: Vec<Flutuante>,
    banco: Vec<Vec<char>>,
    sorteio: Sorteio,
    contador: u64,
}

const ABERTURA: f64 = 1.8;

fn tem_acento(p: &str) -> bool {
    p.chars().any(|c| !c.is_ascii())
}

fn maiuscula(p: &str) -> String {
    let mut c = p.chars();
    match c.next() {
        Some(f) => f.to_uppercase().chain(c).collect(),
        None => String::new(),
    }
}

/// Palavras (ou letras) da fase, já adaptadas ao layout.
pub fn banco(fase: Option<usize>, l: Layout) -> Vec<Vec<char>> {
    let tipo = match fase {
        Some(i) => FASES[i].tipo,
        None => Tipo::Palavras { min: 3, max: 30, acentos: Acentos::Tanto, maiusculas: false },
    };
    let mut v: Vec<Vec<char>> = match tipo {
        Tipo::Letras(s) => {
            let mut v: Vec<Vec<char>> = s.chars().filter(|c| teclado::digitavel(l, *c)).map(|c| vec![c]).collect();
            if v.len() < 5 {
                v = "asdfjkl".chars().map(|c| vec![c]).collect();
            }
            v
        }
        Tipo::Palavras { min, max, acentos, maiusculas } => {
            let mut v: Vec<Vec<char>> = Vec::new();
            for (k, p) in textos::PALAVRAS.iter().enumerate() {
                let n = p.chars().count();
                if n < min || n > max {
                    continue;
                }
                let ac = tem_acento(p);
                if (acentos == Acentos::Sem && ac) || (acentos == Acentos::Com && !ac) {
                    continue;
                }
                // na fase de maiúsculas, mais ou menos metade com maiúscula
                let p = if maiusculas && k % 2 == 0 { maiuscula(p) } else { p.to_string() };
                let a: Vec<char> = teclado::adaptar(l, &p).chars().collect();
                if !a.is_empty() && !v.contains(&a) {
                    v.push(a);
                }
            }
            v
        }
    };
    if v.is_empty() {
        v.push("casa".chars().collect());
    }
    v
}

impl Partida {
    pub fn nova(fase: Option<usize>, l: Layout, semente: u64) -> Partida {
        Partida {
            fase,
            estado: Estado::Abertura,
            palavras: Vec::new(),
            alvo: None,
            digitados: 0,
            pontos: 0,
            vidas: 3,
            feitas: 0,
            sequencia: 0,
            tempo: 0.0,
            prox: ABERTURA,
            pop: 0.0,
            flash_erro: 0.0,
            flash_chao: 0.0,
            particulas: Vec::new(),
            flutuantes: Vec::new(),
            banco: banco(fase, l),
            sorteio: Sorteio::novo(semente),
            contador: 0,
        }
    }

    pub fn ativa(&self) -> bool {
        matches!(self.estado, Estado::Abertura | Estado::Jogando)
    }

    /// Meta de palavras da fase (None no modo sem fim).
    pub fn meta(&self) -> Option<u32> {
        self.fase.map(|i| FASES[i].meta)
    }

    /// Nível do modo sem fim (sobe com os pontos); 1 nas fases.
    pub fn nivel(&self) -> u32 {
        if self.fase.is_some() { 1 } else { 1 + self.pontos / 300 }
    }

    fn parametros(&self) -> (f64, f64, usize) {
        match self.fase {
            Some(i) => (FASES[i].velocidade, FASES[i].intervalo, FASES[i].max_tela),
            None => {
                let n = self.nivel() as f64;
                ((0.045 + 0.008 * n).min(0.13), (2.6 / (1.0 + 0.18 * n)).max(0.8), (3 + self.nivel() as usize).min(8))
            }
        }
    }

    /// Estrelas ao vencer: uma por vida que sobrou.
    pub fn estrelas(&self) -> u8 {
        if self.estado == Estado::Venceu { self.vidas.min(3) as u8 } else { 0 }
    }

    pub fn alvo(&self) -> Option<&Caindo> {
        self.alvo.and_then(|id| self.palavras.iter().find(|p| p.id == id))
    }

    fn aleatorio(&mut self) -> f64 {
        self.sorteio.ate(10_000) as f64 / 10_000.0
    }

    fn soltar(&mut self) {
        // evita repetir a primeira letra de quem já está na tela (assim fica claro qual palavra você começou)
        let mut escolha = self.sorteio.ate(self.banco.len());
        for _ in 0..12 {
            let c0 = self.banco[escolha][0];
            if !self.palavras.iter().any(|p| p.texto[0] == c0) {
                break;
            }
            escolha = self.sorteio.ate(self.banco.len());
        }
        // e evita cair em cima de outra palavra
        let mut x = self.aleatorio();
        for _ in 0..8 {
            if !self.palavras.iter().any(|p| (p.x - x).abs() < 0.18 && p.y < 0.25) {
                break;
            }
            x = self.aleatorio();
        }
        self.contador += 1;
        self.palavras.push(Caindo { id: self.contador, texto: self.banco[escolha].clone(), x, y: -0.02, tremor: 0.0, surgir: 0.0 });
    }

    fn explodir(&mut self, k: usize, pontos: u32) {
        let p = self.palavras.remove(k);
        let n = p.texto.len() as f64;
        for (i, c) in p.texto.iter().enumerate() {
            let desvio = (i as f64 - (n - 1.0) / 2.0) / n.max(1.0);
            let r = self.aleatorio();
            let g = self.aleatorio();
            self.particulas.push(Particula {
                c: *c,
                x: p.x + i as f64 * 0.018,
                y: p.y,
                vx: desvio * 2.0 + (r - 0.5) * 0.8,
                vy: -0.45 - g * 0.35,
                giro: (r - 0.5) * 10.0,
                vida: 1.0,
            });
        }
        self.flutuantes.push(Flutuante { texto: format!("+{pontos}"), x: p.x, y: p.y, vida: 1.0 });
    }

    /// Uma tecla digitada.
    pub fn digitar(&mut self, c: char) -> Vec<Evento> {
        if self.estado != Estado::Jogando {
            return vec![];
        }
        if c == ' ' || c == '\n' || c == '\r' {
            // espaço larga a palavra atual (para trocar de alvo)
            self.alvo = None;
            self.digitados = 0;
            return vec![Evento::Espaco];
        }
        if self.alvo().is_none() {
            // começa a palavra mais perto do chão que começa com essa letra
            let melhor = self
                .palavras
                .iter()
                .filter(|p| p.texto[0] == c)
                .max_by(|a, b| a.y.partial_cmp(&b.y).unwrap_or(std::cmp::Ordering::Equal))
                .map(|p| p.id);
            match melhor {
                Some(id) => {
                    self.alvo = Some(id);
                    self.digitados = 0;
                }
                None => {
                    self.flash_erro = 1.0;
                    self.sequencia = 0;
                    return vec![Evento::Erro];
                }
            }
        }
        let id = self.alvo.unwrap_or(0);
        let Some(k) = self.palavras.iter().position(|p| p.id == id) else { return vec![] };
        let esperado = self.palavras[k].texto.get(self.digitados).copied();
        if esperado != Some(c) {
            self.palavras[k].tremor = 1.0;
            self.flash_erro = 1.0;
            self.sequencia = 0;
            return vec![Evento::Erro];
        }
        self.digitados += 1;
        self.pop = 1.0;
        if self.digitados < self.palavras[k].texto.len() {
            return vec![Evento::Tecla];
        }
        // palavra completa: pontos por letra, bônus por sequência sem erro
        self.sequencia += 1;
        let n = self.palavras[k].texto.len() as u32;
        let ganho = n * 10 + (self.sequencia.min(10) - 1) * 2;
        self.pontos += ganho;
        self.feitas += 1;
        self.explodir(k, ganho);
        self.alvo = None;
        self.digitados = 0;
        let mut ev = vec![Evento::Palavra];
        if self.meta().is_some_and(|m| self.feitas >= m) {
            self.estado = Estado::Venceu;
            // as que sobraram explodem também, de festa
            while !self.palavras.is_empty() {
                self.explodir(0, 0);
            }
            self.flutuantes.retain(|f| f.texto != "+0");
            ev.push(Evento::Venceu);
        }
        ev
    }

    /// Avança `dt` segundos.
    pub fn passo(&mut self, dt: f64) -> Vec<Evento> {
        let mut ev = Vec::new();
        self.pop = (self.pop - dt * 6.0).max(0.0);
        self.flash_erro = (self.flash_erro - dt * 4.0).max(0.0);
        self.flash_chao = (self.flash_chao - dt * 2.5).max(0.0);
        for p in self.particulas.iter_mut() {
            p.x += p.vx * dt * 0.35;
            p.y += p.vy * dt;
            p.vy += 1.6 * dt;
            p.vida -= dt * 1.2;
        }
        self.particulas.retain(|p| p.vida > 0.0);
        for f in self.flutuantes.iter_mut() {
            f.y -= dt * 0.15;
            f.vida -= dt * 1.1;
        }
        self.flutuantes.retain(|f| f.vida > 0.0);
        if !self.ativo_para_mover() {
            return ev;
        }
        self.tempo += dt;
        if self.estado == Estado::Abertura {
            if self.tempo >= ABERTURA {
                self.estado = Estado::Jogando;
            } else {
                return ev;
            }
        }
        let (vel, intervalo, max_tela) = self.parametros();
        if (self.tempo >= self.prox && self.palavras.len() < max_tela) || self.palavras.is_empty() {
            self.soltar();
            self.prox = self.tempo + intervalo;
        }
        for p in self.palavras.iter_mut() {
            p.y += vel * dt;
            p.tremor = (p.tremor - dt * 3.0).max(0.0);
            p.surgir = (p.surgir + dt * 4.0).min(1.0);
        }
        let antes = self.palavras.len();
        let alvo = self.alvo;
        let mut perdeu_alvo = false;
        self.palavras.retain(|p| {
            let fica = p.y < 1.0;
            if !fica && Some(p.id) == alvo {
                perdeu_alvo = true;
            }
            fica
        });
        if perdeu_alvo {
            self.alvo = None;
            self.digitados = 0;
        }
        let perdidas = (antes - self.palavras.len()) as u32;
        if perdidas > 0 {
            self.vidas = self.vidas.saturating_sub(perdidas);
            self.flash_chao = 1.0;
            self.sequencia = 0;
            ev.push(Evento::Vida);
            if self.vidas == 0 {
                self.estado = Estado::Perdeu;
                ev.push(Evento::Perdeu);
            }
        }
        ev
    }

    fn ativo_para_mover(&self) -> bool {
        self.ativa()
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn partida(fase: Option<usize>) -> Partida {
        let mut p = Partida::nova(fase, Layout::Abnt2, 42);
        p.passo(ABERTURA + 0.01);
        assert_eq!(p.estado, Estado::Jogando);
        p
    }

    fn digitar_palavra(p: &mut Partida, k: usize) -> Vec<Evento> {
        let t = p.palavras[k].texto.clone();
        let mut ev = vec![];
        for c in t {
            ev = p.digitar(c);
        }
        ev
    }

    #[test]
    fn fases_tem_palavras() {
        for l in Layout::TODOS {
            for i in 0..FASES.len() {
                assert!(banco(Some(i), l).len() >= 5, "fase {i} {l:?}");
            }
        }
    }

    #[test]
    fn acerta_palavra_e_ganha_pontos() {
        let mut p = partida(Some(2));
        assert_eq!(p.palavras.len(), 1);
        let ev = digitar_palavra(&mut p, 0);
        assert_eq!(ev, vec![Evento::Palavra]);
        assert!(p.palavras.is_empty());
        assert_eq!(p.feitas, 1);
        assert!(p.pontos > 0);
        assert!(!p.particulas.is_empty());
    }

    #[test]
    fn erro_nao_perde_o_progresso() {
        let mut p = partida(Some(3));
        let t = p.palavras[0].texto.clone();
        assert_eq!(p.digitar(t[0]), vec![Evento::Tecla]);
        assert_eq!(p.digitar('#'), vec![Evento::Erro]);
        assert_eq!(p.digitados, 1);
        assert!(p.palavras[0].tremor > 0.0);
    }

    #[test]
    fn perde_vidas_e_termina() {
        let mut p = partida(Some(0));
        for _ in 0..20_000 {
            p.passo(0.05);
            if p.estado == Estado::Perdeu {
                break;
            }
        }
        assert_eq!(p.estado, Estado::Perdeu);
        assert_eq!(p.vidas, 0);
        assert_eq!(p.estrelas(), 0);
    }

    #[test]
    fn vence_a_fase() {
        let mut p = partida(Some(0));
        let mut venceu = false;
        for _ in 0..10_000 {
            p.passo(0.05);
            if !p.palavras.is_empty() {
                if digitar_palavra(&mut p, 0).contains(&Evento::Venceu) {
                    venceu = true;
                    break;
                }
            }
        }
        assert!(venceu);
        assert_eq!(p.estado, Estado::Venceu);
        assert_eq!(p.estrelas(), 3);
    }

    #[test]
    fn sem_fim_acelera() {
        let mut p = partida(None);
        let (v1, _, _) = p.parametros();
        p.pontos = 3000;
        let (v2, _, _) = p.parametros();
        assert!(v2 > v1);
        assert_eq!(p.meta(), None);
    }
}
