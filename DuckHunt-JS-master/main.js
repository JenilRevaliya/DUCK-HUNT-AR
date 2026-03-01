import Game from './src/modules/Game';

document.addEventListener('DOMContentLoaded', function () {

  window.duckHuntGame = new Game({
    spritesheet: 'sprites.json'
  });

  window.duckHuntGame.load();

}, false);
