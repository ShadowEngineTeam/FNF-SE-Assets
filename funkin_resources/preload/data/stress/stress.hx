var videoStart = false;
var story = !PlayState.seenCutscene && PlayState.isStoryMode && !PlayState.chartingMode && PlayState.SONG.variant != "pico";
function onStartCountdown() {
	if (!videoStart && story) {
		videoStart = true;
		if (game.startVideo("stressCutscene", false, true, false, true, false) != null)
			return Function_Stop;
	}
}
