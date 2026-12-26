"""Conteúdo em português: palavras para os exercícios e frases para os testes.
Frases escritas para o Alpendre OS."""

# Palavras comuns do português (minúsculas), das mais simples às com acento e ç.
PALAVRAS = [
    # só fileira do meio (a s d f g h j k l ç)
    "da", "das", "dada", "fada", "fadas", "gala", "sala", "salas", "falas", "fala", "alga", "algas",
    "asa", "asas", "saga", "lá", "já", "há", "faça", "laça", "ala", "alas", "falha", "falhas",
    "galha", "salsa",
    # + e i r u t o
    "se", "de", "do", "dos", "eu", "ela", "ele", "elas", "eles", "isso", "isto", "este", "esta", "ser",
    "ter", "ir", "seu", "sua", "rio", "rua", "tudo", "todo", "toda", "tio", "tia", "dia", "dias",
    "fio", "frio", "fruta", "festa", "teto", "terra", "tarde", "sorte", "forte", "outro", "outra",
    "agora", "ainda", "aqui", "assim", "triste", "feliz", "falar", "olhar", "sair", "jogar", "ler",
    "leite", "sol", "lua", "sal", "uso", "luta", "tela", "tecla", "lista", "artista", "estrada",
    "girafa", "garrafa", "dedo", "dedos", "rede", "sede", "festa", "letra", "letras", "regra",
    "lago", "jardim", "ideia", "idade", "hora", "horas", "lado", "logo", "lugar", "jogo", "jogos",
    # + w q y p
    "quase", "quero", "quer", "que", "quatro", "parte", "porta", "portas", "papel", "pedra", "pai",
    "pato", "prato", "porque", "quilo", "pipoca", "praia", "sapato", "tempo", "aquele", "aquela",
    # + c m v n b x z
    "casa", "carro", "cama", "comer", "como", "com", "cada", "cidade", "certo", "claro", "mesa",
    "mar", "mais", "mas", "mundo", "muito", "muita", "mesmo", "menos", "manter", "nada", "nome",
    "noite", "nunca", "novo", "nova", "nosso", "nossa", "vida", "vez", "ver", "verde", "vento",
    "viagem", "bom", "boa", "bola", "beber", "bem", "banco", "branco", "barco", "zero", "zona",
    "fazer", "dizer", "luz", "paz", "vez", "xadrez", "caixa", "peixe", "baixo", "lixo", "texto",
    "computador", "teclado", "monitor", "janela", "programa", "sistema", "internet", "arquivo",
    "pasta", "imagem", "escola", "livro", "caderno", "amigo", "amiga", "trabalho",
    "conta", "contar", "cantar", "dormir", "acordar", "cozinha", "banheiro", "quarto", "sala",
    # com acentos e ç
    "você", "também", "está", "então", "até", "só", "já", "pé", "café", "avó", "avô", "três",
    "mês", "você", "lâmpada", "música", "página", "número", "fácil", "difícil", "rápido", "árvore",
    "pássaro", "chão", "mão", "pão", "irmão", "coração", "canção", "lição", "ação", "nação",
    "atenção", "informação", "educação", "computação", "começo", "começar", "praça", "cabeça",
    "força", "dança", "criança", "esperança", "açúcar", "maçã", "açaí", "caça", "laço", "braço",
    "português", "inglês", "à", "às", "países", "saúde", "família", "história", "memória",
]

# Frases para testes de velocidade e para a última lição.
FRASES = [
    "A porta azul se abriu e uma luz dourada tomou conta do jardim.",
    "Quem treina um pouco todo dia digita rápido sem olhar para o teclado.",
    "O gato dormiu na janela enquanto a chuva fina caía sobre a cidade.",
    "Cada lição concluída é um passo a mais na sua jornada.",
    "Mantenha os dedos na fileira do meio e use o polegar para o espaço.",
    "A biblioteca estava em silêncio, e os livros pareciam esperar por alguém.",
    "No verão a praia fica cheia, mas no inverno o mar é só do vento.",
    "Precisão vem antes da velocidade: primeiro acerte, depois acelere.",
    "O trem partiu às sete horas e chegou à serra antes do almoço.",
    "Minha avó faz o melhor pão de queijo da rua, quentinho e macio.",
    "Os pássaros cantam cedo, quando o sol ainda está nascendo atrás do morro.",
    "Escrever bem exige atenção: acentos, vírgulas e pontos fazem diferença.",
    "A criança desenhou uma casa, uma árvore e um cachorro de orelhas grandes.",
    "Depois da tempestade, o céu ficou limpo e cheio de estrelas.",
    "Organize suas pastas e salve os arquivos com nomes fáceis de lembrar.",
    "O time treinou a semana toda e venceu o jogo no último minuto.",
    "Uma xícara de café, um bom livro e a tarde passa sem pressa.",
    "Na feira havia maçã, banana, laranja, abacaxi e muito açaí.",
    "Quem chega primeiro abre a porta e acende as luzes da sala.",
    "Digitar sem olhar para as teclas é como andar de bicicleta: nunca se esquece.",
    "O barco atravessou o rio devagar, levando três famílias para a outra margem.",
    "Ela guardou a carta numa caixa de madeira, junto com fotos antigas.",
    "Às vezes a melhor ideia aparece quando estamos caminhando sem destino.",
    "O computador ligou, a tela acendeu e a aula de digitação começou.",
    "Respire fundo, relaxe os ombros e deixe os dedos encontrarem o caminho.",
    "Na escola, aprendemos que ler todos os dias abre portas para o mundo.",
]

# Frases com sentido para os níveis mais fáceis (corrida, lições). Todas em minúsculas e sem
# pontuação; as "curtas" só têm palavras de até 6 letras; "curtas" e "simples" não têm
# acento nem ç (servem para quem ainda não aprendeu essas teclas).
FRASES_CURTAS = [
    "o gato subiu no muro", "a bola caiu no rio", "meu pai faz um bolo", "o sol nasce cedo",
    "a lua brilha no mar", "ana tem uma gata", "o vento leva a folha", "eu gosto de suco de uva",
    "a casa tem uma porta azul", "o pato nada no lago", "leia um livro por dia", "o carro para no sinal",
    "a festa foi boa", "meu tio mora na serra", "a rosa tem cheiro bom", "o peixe nada no rio",
    "a vaca come capim", "eu tomo suco de manga", "o trem passa pela vila", "a menina pula corda",
    "o menino joga bola", "a chuva molha a rua", "ele abriu a janela", "ela fechou a porta",
    "o time ganhou o jogo", "a mesa tem seis pratos", "o fogo aquece a sala", "a nuvem cobre o sol",
    "o rato fugiu do gato", "a mala ficou no carro", "eu vou ao parque", "o dia foi longo",
    "a noite foi fria", "tudo deu certo hoje", "o barco saiu cedo", "minha tia faz doce de leite",
    "o lobo uiva para a lua", "a flor abriu no jardim", "o papel caiu da mesa", "ele toca piano",
    "ela canta muito bem", "o sapo pula na lagoa", "a escola abre cedo", "o livro tem uma capa verde",
    "vamos ao cinema hoje", "o cheiro do bolo enche a casa", "a pipa voa alto", "o urso come mel",
    "abra a porta e entre", "feche a janela antes de sair", "o dedo fica sobre a tecla",
]

FRASES_SIMPLES = [
    "o cachorro dormiu perto da porta da cozinha", "o mercado abre cedo e fecha tarde",
    "o vizinho plantou um limoeiro no quintal", "a menina escreveu uma carta para o primo",
    "os meninos jogaram futebol depois da aula", "o motorista parou o carro perto da escola",
    "a cozinha ficou cheirando a bolo de cenoura", "o gato preto subiu no telhado da casa",
    "ontem choveu muito e a rua ficou alagada", "o computador novo chegou numa caixa grande",
    "vamos estudar juntos para a prova de sexta", "o passarinho fez um ninho no galho mais alto",
    "o padeiro acorda cedo para assar os biscoitos", "a biblioteca fica aberta durante a tarde",
    "o jardineiro cortou a grama e regou as flores", "meu amigo trouxe um presente para a festa",
    "o trem chegou atrasado mais uma vez", "a cidade acordou coberta de neblina",
    "os alunos ficaram quietos durante a leitura", "o cientista observou as estrelas com uma luneta",
    "a enfermeira cuidou do paciente com carinho", "o pescador voltou com o barco cheio de peixes",
    "a costureira fez um vestido azul para a noiva", "o bombeiro subiu a escada para salvar o gato",
    "o carteiro entregou todas as cartas logo cedo", "depois do jantar contamos piadas na varanda",
    "quem treina todo dia digita sem olhar para o teclado", "mantenha os dedos na fileira do meio",
    "a janela da sala ficou aberta a noite toda", "o vento forte derrubou as folhas secas",
    "a banda tocou durante toda a festa", "o menino guardou os brinquedos na caixa",
    "a vizinha fez um bolo de chocolate para todos", "o cavalo correu pelo campo verde",
    "os primos brincaram no quintal o dia inteiro", "o pintor deixou a parede amarela",
    "a padaria vende biscoitos e bolos", "meu primo aprendeu a nadar no clube",
    "a turma visitou o museu da cidade", "o professor pediu para todos sentarem",
]

# Com acentos e ç (corrida "Centro da cidade", lições de acentos e de ç).
FRASES_ACENTOS = [
    "a criança comeu maçã no café da manhã", "você já visitou o pantanal",
    "o avião pousou às três horas da tarde", "a lição de hoje é sobre acentos",
    "minha mãe faz o melhor pão de queijo", "o ônibus parou na praça da estação",
    "não esqueça o casaco na escola", "a música começou e todos cantaram juntos",
    "o médico pediu exames de saúde", "a família viajou para o nordeste no verão",
    "o coração bate mais forte na corrida", "a avó contou uma história antiga",
    "o pássaro fez o ninho na árvore", "a atenção é o segredo da digitação",
    "o café está quente e o pão está fresco", "o açúcar acabou e o suco ficou azedo",
    "o português tem acentos e cedilha", "as crianças brincam na calçada até o anoitecer",
    "o espetáculo começou às oito horas", "a ponte é longa e o rio é profundo",
    "o técnico explicou a lição com calma", "o irmão mais velho estuda química",
    "a única saída era pela janela da cozinha", "o time de vôlei treinou três horas",
    "as férias começam na próxima semana", "o caminhão trouxe as cadeiras da reunião",
    "o mapa mostra o caminho até a fazenda", "a lâmpada queimou e a sala ficou escura",
    "o jacaré tomava sol na beira do rio", "a canção falava de amor e saudade",
    "a informação chegou pelo rádio", "o pé de feijão cresceu muito rápido",
    "a direção do vento mudou de repente", "o país inteiro torceu pela seleção",
    "a apresentação foi um sucesso", "a máquina de lavar fez um barulho estranho",
    "o ônibus estava lotado às seis da manhã", "a ação começa quando você aperta a tecla",
    "o órgão da igreja tocou no casamento", "você pode me emprestar o lápis",
    "a cebola e o alho dão sabor à comida", "o almoço de domingo reúne a família",
]

# Com números (lição de números).
FRASES_NUMEROS = [
    "o ônibus 875 passa às 7 horas", "comprei 12 ovos e 3 litros de leite", "a sala 204 fica no segundo andar",
    "o jogo terminou 2 a 1", "o livro tem 320 páginas", "moro no número 58 da rua das flores",
    "a reunião começa às 14 horas", "faltam 30 dias para as férias", "o trem sai da plataforma 9",
    "a turma tem 25 alunos", "o bolo leva 4 ovos e 2 xícaras de farinha", "meu telefone tem 11 dígitos",
    "o prédio tem 15 andares", "a corrida tem 5 quilômetros", "nasci em 1990 numa cidade pequena",
    "o filme dura 2 horas e 10 minutos", "paguei 45 reais na conta de luz", "a loja abre às 8 e fecha às 18",
    "o ano tem 365 dias e 12 meses", "a senha tem 6 números", "o time marcou 3 gols em 10 minutos",
    "a estrada tem 80 quilômetros de curvas", "o ônibus 701 vai até o centro", "guardei 100 fotos no computador",
    "a festa será no dia 21",
]
