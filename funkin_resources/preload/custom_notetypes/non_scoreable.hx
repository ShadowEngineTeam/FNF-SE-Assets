// Doesn't change the score or accuracy, and can be missed
function onSpawnNote(note)
	if (note.noteType == "non_scoreable")
	{
		note.ratingDisabled = true;
		// Botplay wouldn't hit it
		note.ignoreNote = note.mustPress && !game.cpuControlled;
	}
