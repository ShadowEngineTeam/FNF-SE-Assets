var startB = false;
var cutsceneTimers:Array<FlxTimer> = [];
function onEndSong(){
	if (!startB && PlayState.isStoryMode && !PlayState.chartingMode){
		startB = true;
		if (startCutscene()) return Function_Stop;
	}
	cancelCutsceneTimers();
}

function cancelCutsceneTimers() {
	for (timer in cutsceneTimers) timer.cancel();
	cutsceneTimers = [];
}

function onDestroy() {
	cancelCutsceneTimers();
}

function getSteps(seconds:Float){
	return seconds / (Conductor.stepCrochet / 1000);
}

// The video starts hidden while the stage plays its first seconds, as in Funkin.
function startCutscene() {
	var video = game.startVideo("2hotCutscene", false, true, false, true, false);
	if (video == null) return false;
	camHUD.visible = false;
	video.visible = false;

	var neneDance = new FlxTimer().start(60 / 86.5, function(_) {
		if (gf != null && gf.isAnimationFinished()) gf.dance();
	}, 0);
	cutsceneTimers.push(neneDance);
	if (gf != null) {
		gf.danced = true;
		gf.dance();
	}

	cutsceneTimers.push(new FlxTimer().start(1, function(_) {
		game.triggerEvent("Focus Camera", "", "1539,833.5," + getSteps(2) + ",quadInOut");
		game.triggerEvent("Zoom Camera", getSteps(2) + ",0.69", "quadInOut");
	}));
	cutsceneTimers.push(new FlxTimer().start(2, function(_) {
		boyfriend.playAnim("pissed", true);
		boyfriend.specialAnim = true;
	}));
	cutsceneTimers.push(new FlxTimer().start(2.5, function(_) {
		dad.playAnim("pissed", true);
		dad.specialAnim = true;
	}));
	cutsceneTimers.push(new FlxTimer().start(6, function(_) {
		neneDance.cancel();
		video.visible = true;
	}));
	return true;
}
