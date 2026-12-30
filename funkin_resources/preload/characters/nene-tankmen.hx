import backend.audio.SoundLevels;
import backend.CoolUtil;
import animate.FlxAnimate;
import objects.BGSprite;
import shaders.AdjustColorShader;

var vizAdjustColor:AdjustColorShader;
var abotTextureSwapShader:FlxRuntimeShader;
var sound = new SoundLevels(7);
var add:Bool = false;
var neneAbot:FlxAnimate;
var stereoBG:FlxSprite;
var visSystem:FlxSpriteGroup;
var eyeWhites:FlxSprite;
var pupil:FlxAnimate;
var comboHeart:FlxSprite;
function onCreate() {
	neneAbot = new FlxAnimate();
	neneAbot.frames = Paths.getTextureAtlas("characters/abot/abotSystem");
	neneAbot.anim.addBySymbol("idle", "Abot System", 24, false);
	
	visSystem = new FlxSpriteGroup();
	for (i in 0...7){
		var x = [0,59,115,181,235,287,338][i];
		var y = [0,-8,-11.5,-11.9,-11.4,-4.4,3.6][i];
		var newHs = new BGSprite("characters/abot/aBotViz", x, y, 1, 1, ["viz" + (i + 1)]);
		var vizAdjustColor = new AdjustColorShader();
		vizAdjustColor.brightness = -12;
		vizAdjustColor.hue = -30;
		vizAdjustColor.contrast = 0;
		vizAdjustColor.saturation = -10;
		newHs.shader = vizAdjustColor;
		visSystem.add(newHs);
	}

	stereoBG = new FlxSprite().loadGraphic(Paths.image("characters/abot/stereoBG"));
	
	eyeWhites = new FlxSprite().makeGraphic(160,60);
	
	pupil = new FlxAnimate();
	pupil.frames = Paths.getTextureAtlas("characters/abot/systemEyes");
	pupil.anim.addBySymbolIndices("left", "a bot eyes lookin", CoolUtil.numberArray(16), 24, false);
	pupil.anim.addBySymbolIndices("right", "a bot eyes lookin",CoolUtil.numberArray(32,17),24, false);
	
	var adjustColor = new AdjustColorShader();
	adjustColor.brightness = -40;
	adjustColor.hue = -40;
	adjustColor.contrast = -25;
	adjustColor.saturation = -20;
	stereoBG.shader = adjustColor;
	pupil.shader = adjustColor;
	neneAbot.shader = adjustColor;

	comboHeart = new FlxSprite();
	comboHeart.frames = Paths.getSparrowAtlas("characters/neneComboHeart");
	comboHeart.animation.addByPrefix("idle", "hearts aflutter", 24, false);
	comboHeart.shader = adjustColor;
	comboHeart.visible = false;
	comboHeart.animation.onFinish.add(function(name) comboHeart.visible = false);

	game.startHScriptsNamed("characters/nene-knife");
}

function onCreatePost()
{
	game.gf.animation.onFrameChange.add(function(name, frameNumber, frameIndex) {
		if (name == "combo50" && frameNumber == 0)
		{
			comboHeart.visible = true;
			comboHeart.animation.play("idle", true);
		}
	});
}
/*
-- normal 
-- raise knife
-- holding knife
-- throw at pico (I lazy to do)
*/
var curTarget = 1;
function onUpdatePost(elapsed) {
	if (!add){
		//easier to use than fucking instance add
		gfGroup.insert(0, neneAbot);
		gfGroup.insert(0, visSystem);
		gfGroup.insert(0, stereoBG);
		gfGroup.insert(0, pupil);
		gfGroup.insert(0, eyeWhites);
		gfGroup.add(comboHeart);
		add = true;
	}
	if (game.camFollow.x < (game.gf.getMidpoint().x - 30) && curTarget != 0){
		curTarget = 0;
		pupil.anim.play("left");
	}
	if (game.camFollow.x > (game.gf.getMidpoint().x + 30) && curTarget != 1) {
		curTarget = 1;
		pupil.anim.play("right");
	}
	neneAbot.setPosition(game.gf.x - 110, game.gf.y + 329);
	visSystem.setPosition(neneAbot.x + 207, neneAbot.y + 94);
	eyeWhites.setPosition(neneAbot.x + 40, neneAbot.y + 230);
	pupil.setPosition(neneAbot.x + 50, neneAbot.y + 238);
	stereoBG.setPosition(neneAbot.x + 150, neneAbot.y + 30);
	comboHeart.setPosition(game.gf.x + 174.5, game.gf.y - 66);
	var levels = sound.update();
	for (i in 0...visSystem.length){
		var vis = visSystem.members[i];
		var animFrame = Math.round(levels[i] * 5);
		vis.visible = animFrame > 0;
		animFrame = Math.floor(Math.max(0, Math.min(5, animFrame)));
		vis.animation.curAnim.curFrame = Math.abs(animFrame - 5);
	}
}
function onBeatHit() neneAbot.anim.play("idle",true, false,1);

function onDestroy()
{
	sound.destroy();
}
