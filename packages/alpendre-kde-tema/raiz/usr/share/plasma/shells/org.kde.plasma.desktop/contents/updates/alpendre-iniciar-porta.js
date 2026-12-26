// Alpendre OS: troca o ícone do botão Iniciar pela porta do Alpendre (roda uma vez por usuário).
// Não mexe em quem já escolheu outro ícone.
panels().forEach(function (p) {
  p.widgets("org.kde.plasma.kickoff").forEach(function (w) {
    w.currentConfigGroup = ["General"];
    var atual = w.readConfig("icon", "");
    if (atual === "" || atual.indexOf("start-here") === 0) {
      w.writeConfig("icon", "alpendre-iniciar");
    }
  });
});
