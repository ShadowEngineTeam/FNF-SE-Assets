import backend.HapticUtil;
import objects.BGSprite;
import substates.GameOverSubstate;
import flixel.addons.display.FlxBackdrop;
import shaders.AdjustColorShader;

var car:BGSprite;
var bgLimo:BGSprite;
var boyfriendPole:BGSprite;
var boyfriendLight:BGSprite;
var warning:BGSprite;
var henchmenGroup:FlxSpriteGroup;
var lampPole:FlxSpriteGroup;
var poleLamp:FlxSpriteGroup;
var mist1,mist2,mist3,mist4,mist5;
var star:BGSprite;
var colorShader;
function onCreate(){
	if (PlayState.SONG.song.toLowerCase() == "milf") {
		#if FEATURE_MOBILE_CONTROLS
		game.needsExtraButton = true;
		#end
		warning = new BGSprite("stages/limo/warning", 0, 0, 0, 0, ["warning"], true);
		warning.animation.curAnim.frameRate = 12;
		warning.cameras = [game.camHUD];
		warning.screenCenter();
		warning.y = ClientPrefs.data.downScroll ? 140 : 40;
		warning.visible = false;
		add(warning);
	}
	var solidCover:FlxSprite = new FlxSprite(-5000, -3000).makeGraphic(1, 1, 0xFFFFFFFF);
	solidCover.scale.set(10000, 10000);
	solidCover.updateHitbox();
	solidCover.scrollFactor.set();
	insert(members.indexOf(gfGroup), solidCover);

	var limoSunset:BGSprite = new BGSprite("stages/limo/erect/limoSunset", -625, -550, 0.1, 0.1);
	insert(members.indexOf(gfGroup), limoSunset);
	
		
	star = new BGSprite("stages/limo/erect/shooting star", 200, 0, 0.12, 0.12, ["shooting star"]);
	insert(members.indexOf(gfGroup), star);
	star.blend = 0;
	
	lampPole = new FlxSpriteGroup(0, -20);
	poleLamp = new FlxSpriteGroup(0, -50);
	for (i in 0...4){
		var pole:BGSprite = new BGSprite("stages/limo/highwayPoleTall", -750 + 750 * i, 0, 0.9, 0.9);
		lampPole.add(pole);
		
		var light:BGSprite = new BGSprite("stages/limo/highwayLight", -750 + 750 * i, 0, 0.9, 0.9);
		poleLamp.add(light);
	}
	
	insert(members.indexOf(gfGroup), lampPole);
	insert(members.indexOf(gfGroup), poleLamp);
	
	boyfriendPole = new BGSprite("stages/limo/highwayPole", -750, 250);
	insert(members.indexOf(gfGroup), boyfriendPole);
	
	boyfriendLight = new BGSprite("stages/limo/highwayLight", -750, 150);
	insert(members.indexOf(gfGroup), boyfriendLight);
	
	mist5 = new FlxBackdrop(Paths.image('stages/limo/erect/mistFront'), 0x01);
	mist5.setPosition(-650, -400);
	mist5.scrollFactor.set(0.2, 0.2);
	mist5.blend = 0;
	mist5.color = 0xFFE7A480;
	mist5.alpha = 1;
	mist5.velocity.x = 100;
	mist5.scale.set(1.5, 1.5);
	insert(members.indexOf(gfGroup), mist5);

	
	bgLimo = new BGSprite("stages/limo/erect/bgLimo", -200, 480, 0.4, 0.4, ["background limo blue"], true);
	insert(members.indexOf(gfGroup), bgLimo);
	
	henchmenGroup = new FlxSpriteGroup(100,100);
	henchmenGroup.scrollFactor.set(0.4,0.4);
	for (i in 0...5){
		var sprite:BGSprite = new BGSprite("stages/limo/henchmen", 300 * i, 0, 0.4, 0.4, ["hench"]);
		sprite.animation.addByIndices("danceLeft","hench dancing",[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14],"",24,false);
		sprite.animation.addByIndices("danceRight", "hench dancing", [15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29],"",24, false);
		sprite.animation.addByPrefix("hit1", "hench hit 1",24, false);
		sprite.animation.addByPrefix("hit2", "hench hit 2",24, false);
		sprite.animation.play("danceLeft");
		henchmenGroup.add(sprite);
	}
	insert(members.indexOf(gfGroup), henchmenGroup);
	
	mist4 = new FlxBackdrop(Paths.image('stages/limo/erect/mistBack'), 0x01);
	mist4.setPosition(-650, -380);
	mist4.scrollFactor.set(0.6, 0.6);
	mist4.blend = 0;
	mist4.color = 0xFF9c77c7;
	mist4.alpha = 1;
	mist4.velocity.x = 700;
	mist4.scale.set(1.5, 1.5);
	insert(members.indexOf(gfGroup), mist4);
	
	mist3 = new FlxBackdrop(Paths.image('stages/limo/erect/mistFront'), 0x01);
	mist3.setPosition(-650, -100);
	mist3.scrollFactor.set(0.8, 0.8);
	mist3.blend = 0;
	mist3.color = 0xFFa7d9be;
	mist3.alpha = 0.5;
	mist3.velocity.x = 900;
	mist3.scale.set(1.5, 1.5);
	insert(members.indexOf(gfGroup), mist3);

	
	var limoDrive = new BGSprite("stages/limo/erect/limoDrive", -120, 520, 1, 1, ["Limo stage"], true);
	insert(members.indexOf(gfGroup) + 1, limoDrive);
	
	remove(game.boyfriendGroup);
	insert(members.indexOf(limoDrive) + 1, game.boyfriendGroup);

	if (PlayState.SONG.song.toLowerCase() == "milf") {
		remove(boyfriendLight);
		insert(members.indexOf(game.boyfriendGroup) + 1, boyfriendLight);
	}
	
	mist1 = new FlxBackdrop(Paths.image('stages/limo/erect/mistFront'), 0x01);
	mist1.setPosition(-650, -100);
	mist1.scrollFactor.set(1.1, 1.1);
	mist1.blend = 0;
	mist1.color = 0xFFc6bfde;
	mist1.alpha = 0.4;
	mist1.velocity.x = 1700;
	mist1.scale.set(1.3, 1.3);
	add(mist1);
	
	mist2 = new FlxBackdrop(Paths.image('stages/limo/erect/mistBack'), 0x01);
	mist2.setPosition(-650, -100);
	mist2.scrollFactor.set(1.2, 1.2);
	mist2.blend = 0;
	mist2.color = 0xFF6a4da1;
	mist2.alpha = 1;
	mist2.velocity.x = 2100;
	add(mist2);
	
	car = new BGSprite("stages/limo/fastCarLol", -12600, 160);
	add(car);
	if (ClientPrefs.data.lowQuality){
		for (i in [mist1,mist2,mist3,mist4,mist5]) remove(i);
	}
}
var shootingStarBeat:Int = 0;
var shootingStarOffset:Int = 2;
var _timer = 0;
function onCreatePost(){
	colorShader = new AdjustColorShader();
	colorShader.hue = -30;
	colorShader.saturation = -20;
	colorShader.contrast = 0;
	colorShader.brightness = -30;
	for (i in poleLamp) i.shader = colorShader;
	for (i in lampPole) i.shader = colorShader;
	boyfriendLight.shader = boyfriendPole.shader = colorShader;
	for (i in henchmenGroup) i.shader = colorShader;
	if (!ClientPrefs.data.shaders) return;
	for(i in[dad,boyfriend,gf])i.shader=colorShader;
}
function doShootingStar(beat:Int) {
	star.x = FlxG.random.int(50, 900);
	star.y = FlxG.random.int(-10, 20);
	star.flipX = FlxG.random.bool(50);
	star.dance();

	shootingStarBeat = beat;
	shootingStarOffset = FlxG.random.int(4, 8);
}
var car_can_pass = true;
var doCarHaptics = false;
function carGoInto300Kilometer(){
	FlxG.sound.play(Paths.sound("limo/carPass" + FlxG.random.int(0, 1)), 0.7);
	car.x = -12600;
	car.active = true;
	car.velocity.x = (FlxG.random.int(170, 220) / FlxG.elapsed) * 3;
	car.y = FlxG.random.int(140, 250);
	car_can_pass = false;
	new FlxTimer().start(1, function(_) doCarHaptics = true);
	new FlxTimer().start(1.4, function(_) doCarHaptics = false);
	new FlxTimer().start(2, function() {
		car_can_pass = true;
		car.velocity.x = 0;
		car.x = -12600;
	});
}
function onBeatHit() {
	if (FlxG.random.bool(10) && curBeat > (shootingStarBeat + shootingStarOffset)) doShootingStar(curBeat);
	if (FlxG.random.bool(10) && car_can_pass) carGoInto300Kilometer();
	for (i in henchmenGroup) {
		if (StringTools.startsWith(i.animation.curAnim.name, "dance")) {
			i.animation.play(curBeat % 2 == 0 ? "danceRight" : "danceLeft");
		}
	}
}
function moveLamp(){
	for (i in 0...4) {
		var lamp = lampPole.members[i];
		lamp.active = true;
		lamp.velocity.x = 75 / FlxG.elapsed * game.playbackRate;
		if (lamp.x > 2250) lamp.x = -750;
		poleLamp.members[i].x = lamp.x - 120;
	}
}
function moveBFPole(){
	boyfriendPole.active = true;
	boyfriendPole.velocity.x = 4500 * game.playbackRate;
	boyfriendLight.x = boyfriendPole.x - 180;
}
var doHit = false;
var warned = false;
var didDodge = false;
// Milliseconds: the warning comes 1.2s before the lamp reaches BF, and a dodge still counts slightly after it
var lampHitTime = 430;
var warnTime = 1200;
var lateDodgeTime = 120;
function updateDodge(){
	var untilHit = lambPoleTime + lampHitTime - Conductor.songPosition;
	if (untilHit > warnTime || doHit) return;

	if (!warned) {
		warned = true;
		warning.visible = true;
		FlxG.sound.play(Paths.sound("limo/warning"));
		warning.scale.set(1.4, 1.4);
		FlxTween.tween(warning.scale, {x: 1, y: 1}, 0.2, {ease: FlxEase.backOut});
		if (gf != null) {
			gf.playAnim("duck");
			gf.skipDance = true;
			gf.specialAnim = true;
		}
	}
	if (#if FEATURE_MOBILE_CONTROLS game.mobileControls.buttonExtra.justPressed || #end FlxG.keys.justPressed.SPACE || game.cpuControlled) didDodge = true;
	if (didDodge && !game.cpuControlled) warning.visible = false;

	if (untilHit <= (didDodge ? 0 : -lateDodgeTime)) {
		doHit = true;
		warning.visible = false;
		if (gf != null) gf.skipDance = false;
		doLampHit();
	}
}
function resetBFPole(){
	boyfriendPole.velocity.x = 0;
	boyfriendPole.x = -750;
	boyfriendLight.x = boyfriendPole.x - 180;
}
var diedByPole = false;
var lambPoleTime = 1000; //47900;
function onUpdate(elapsed){
	if (doCarHaptics)
		HapticUtil.vibrate(0, 0.05, 0.25, 0);
	_timer += elapsed;
	mist1.y = 100 + (Math.sin(_timer) * 200);
	mist2.y = 0 + (Math.sin(_timer * 0.8) * 100);
	mist3.y = -20 + (Math.sin(_timer * 0.5) * 200);
	mist4.y = -180 + (Math.sin(_timer * 0.4) * 300);
	mist5.y = -450 + (Math.sin(_timer * 0.2) * 150);
	moveLamp();
	henchmenGroup.x = bgLimo.x + 300;
	if (warning != null) updateDodge();
	if (Conductor.songPosition > lambPoleTime){
		moveBFPole();
		if (Conductor.songPosition > lambPoleTime + 900){
			lambPoleTime += 900 + FlxG.random.float(1.5, 3) * 10000;
			warned = doHit = didDodge = false;
		}
		
		for (i in 0...henchmenGroup.length){
			var henchman = henchmenGroup.members[i];
			var x = henchman.x;
			var center = henchman.getMidpoint().x + 300;
			var lamp = boyfriendPole.getGraphicMidpoint().x;
			if (lamp >= x && henchman.visible) {
				var oX = Math.max(0, lamp - x) - 30;
				var oY = 0;
				if (StringTools.startsWith(henchman.animation.curAnim.name, "dance")) {
					henchman.animation.play("hit" + FlxG.random.int(1,2));
				}
				if (henchman.animation.curAnim.name == "hit2") oY = -100;
				henchman.offset.set(-oX, oY);
				if (lamp >= center) {
					gibHenchman(henchman);
					henchman.visible = false;
					// it loud as fuck 
					if (i == 0) FlxG.sound.play(Paths.sound("limo/dancerdeath"), 0.3);
				}
			}
		}
	} else {
		resetBFPole();
	}
	if (!henchmenGroup.members[4].visible && !doTweenLimo){
		doTweenLimo = true;
		FlxTween.tween(bgLimo, {x: 1800}, 1, {ease:FlxEase.backIn, onComplete: function(){
			FlxTween.tween(bgLimo, {x: -200}, 3, {ease: FlxEase.backOut});
			for (i in henchmenGroup) {
				i.visible = true;
				i.animation.play("danceLeft");
				i.offset.set();
			}
			doTweenLimo = false;
		}});
	}
}
function onCountdownTick(t) {
	for (i in henchmenGroup) {
		if (StringTools.startsWith(i.animation.curAnim.name, "dance")) {
			i.animation.play(curBeat % 2 == 0 ? "danceRight" : "danceLeft");
		}
	}
}
function onGameOverStart(){
	if (diedByPole){
		var dead = GameOverSubstate.instance.boyfriend;
		dead.active = true;
		dead.velocity.set(4500, -900); // as fast as the lamp
		dead.angularVelocity = 900;
	}
}
function goodNoteHitPre(n){
	if (boyfriend.anim.curAnim.name == "dodge" || boyfriend.anim.curAnim.name == "hurt") {
		n.noAnimation = true;
	}
}
function doLampHit(){
	if (didDodge) {
		boyfriend.playAnim("dodge");
		boyfriend.specialAnim = true;
		FlxG.sound.play(Paths.sound("limo/Light_Pass_Head_" + FlxG.random.int(1, 4)));
	} else {
		var healthLose = 0.5;
		if (game.health - healthLose <= 0) {
			diedByPole = true;
			// Only the mic drop, as the hit below replaces the usual dying sound
			if (GameOverSubstate.deathSoundName == "fnf_loss_sfx") GameOverSubstate.deathSoundName = "limo/fnf_loss_sfx-lamp";
		}
		game.health -= healthLose;
		boyfriend.playAnim("hurt");
		boyfriend.specialAnim = true;
		FlxG.sound.play(Paths.sound("limo/BF_Hit_by_Passing_Light"));
		
	}
}
function createGib(type:Int) {
	var random:Bool = FlxG.random.bool();
	var animationName = "";
	switch(type) {
		case 0:
			animationName = "hench head spin " + (random ? "1" : "2");
		case 1:
			animationName = "hench arm spin " + (random ? "1" : "2");
		case 2:
			animationName = "hench leg spin " + (random ? "1" : "2");
		default:
	}
	var gibSprite:BGSprite = new BGSprite("stages/limo/henchmen", 0, 0, 0.4, 0.4, [animationName], true);
	gibSprite.animation.curAnim.frameRate = FlxG.random.int(15, 45);
	gibSprite.angle = FlxG.random.int(0, 360);
	gibSprite.active = true;
	gibSprite.velocity.x = FlxG.random.int(-20, -1000);
	gibSprite.velocity.y = FlxG.random.int(-20, -260);
	gibSprite.maxVelocity.x = gibSprite.maxVelocity.y = 0;
	gibSprite.acceleration.y = FlxG.random.int(400, 1400);
	gibSprite.acceleration.x = 8000;
	return gibSprite;
}
var gibs:Array<FlxSprite> = [];
function gibHenchman(target:FlxSprite) {
	var headGib = createGib(0);
	headGib.x = target.x + FlxG.random.int(-20, 20);
	headGib.y = target.y + 50;
	insert(members.indexOf(henchmenGroup) + 1, headGib);
	gibs.push(headGib);

	var armGib = createGib(1);
	armGib.x = target.x + 160 + FlxG.random.int(-20, 20);
	armGib.y = target.y + 200;
	insert(members.indexOf(henchmenGroup) + 1, armGib);
	gibs.push(armGib);

	var legGib = createGib(2);
	legGib.x = target.x + 200 + FlxG.random.int(-20, 20);
	legGib.y = target.y;
	insert(members.indexOf(henchmenGroup) + 1, legGib);
	gibs.push(legGib);
	
	

	var bloodEffect:BGSprite = new BGSprite("stages/limo/effects", target.x - 110, target.y + 20, 0.4, 0.4, ["blood 1"]);
	bloodEffect.angle = -90;
	bloodEffect.flipX = true;
	insert(members.indexOf(henchmenGroup) + 1, bloodEffect);
	gibs.push(bloodEffect);
	bloodEffect.animation.finishCallback = function(_name) {
		remove(bloodEffect);
		gibs.remove(bloodEffect);
	}
	legGib.shader = headGib.shader = bloodEffect.shader = armGib.shader = target.shader;
	new FlxTimer().start(1, function() {destroyAllGibs();});
}
function destroyAllGibs() {
	for (gib in gibs) {
		gib.kill();
		remove(gib);
	}
	gibs = [];
}