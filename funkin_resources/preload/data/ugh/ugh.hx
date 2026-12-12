var videoStart = false;
var story = !PlayState.seenCutscene && PlayState.isStoryMode && !PlayState.chartingMode;
function onStartCountdown() {
	if (!videoStart && story) {
		videoStart = true;
		if (game.startVideo("ughCutscene", false, true, false, true, false) != null)
			return Function_Stop;
	}
}
