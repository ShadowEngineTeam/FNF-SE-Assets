import backend.HapticUtil;


var start = false;
var seen = !PlayState.seenCutscene;
function onStartCountdown() {
	if (!start && seen && !PlayState.chartingMode) {
		start = true;
		if (!game.startDialogue("pico/dialogue")) return;
		FlxG.sound.play(Paths.sound("dialogue/roses/angry-appear"));
		HapticUtil.vibrate(0.1, 0.5, 1, 1);
		return Function_Stop;
	}
}
