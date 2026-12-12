import psychlua.LuaUtils;
var start = false;
function onEndSong(){
	// had to sperate:sob:
	if (!PlayState.isStoryMode || PlayState.chartingMode) return;
	if (start) return;
	start = true;
	if (game.startVideo("blazinCutscene", false, true, false, true, false) != null)
		return LuaUtils.Function_Stop;
}
