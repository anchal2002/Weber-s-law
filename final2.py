# multimodal_weber_size_2IFC.py
# Multimodal Weber's Law – 2-Interval Forced Choice (2IFC)
# Visual size discrimination (circle radius) + optional audio
# Staircases: visual -> proportion (ΔS/S), audio -> dB

from psychopy import visual, core, event, data, gui, monitors, sound
import random, csv, os, math, time
import numpy as np

# --------------------------
# Experiment setup
# --------------------------
expName = 'MultimodalWeber_Size_2IFC'
expInfo = {
    'participant': '',
    'session': '001',
    'condition': ['Visual_Only', 'Audio_Only', 'Congruent'],
    'run_calibration': True
}
dlg = gui.DlgFromDict(expInfo, title=expName, order=['participant','session','condition','run_calibration'])
if not dlg.OK:
    core.quit()

# DlgFromDict sometimes returns the selected list element; ensure a string
condition = expInfo['condition']
if isinstance(condition, (list, tuple)):
    condition = condition[0]
expInfo['condition'] = condition

# File setup
os.makedirs('data', exist_ok=True)
timestamp = time.strftime("%Y%m%d_%H%M%S")
filename = f"data/{expInfo['participant']}_{condition}_{timestamp}"

# --------------------------
# Window / monitor
# --------------------------
mon = monitors.Monitor('testMonitor')
mon.setGamma(1.0)
mon.saveMon()

win = visual.Window(fullscr=True,
                    color=[-1,-1,-1],
                    units='height',
                    monitor=mon,
                    colorSpace='rgb',
                    allowGUI=True,
                    gammaErrorPolicy='warn')

# --------------------------
# Condition flags
# --------------------------
is_visual = condition in ['Visual_Only', 'Congruent']
is_audio  = condition in ['Audio_Only', 'Congruent']
is_congruent = condition == 'Congruent'
attend_visual = condition in ['Visual_Only', 'Congruent']
attend_audio = condition == 'Audio_Only'

print(f"\n{'='*60}")
print(f"CONDITION: {condition}")
print(f"Visual: {is_visual} | Audio: {is_audio} | Congruent: {is_congruent}")
print(f"Attending to: {'VISUAL' if attend_visual else 'AUDIO'}")
print(f"{'='*60}\n")

# --------------------------
# Basic stimuli
# --------------------------
fixation = visual.TextStim(win, text='+', height=0.08, color=[1,1,1])
central_patch = visual.Circle(win, radius=0.12, pos=(0,0), lineColor=None, fillColor=[1,1,1])
interval1_label = visual.TextStim(win, text='Interval 1', pos=[0, 0.35], height=0.04, color=[1,1,1])
interval2_label = visual.TextStim(win, text='Interval 2', pos=[0, 0.35], height=0.04, color=[1,1,1])
response_prompt = visual.TextStim(win, 
    text='Which was LARGER?\n\n1 = First Interval\n2 = Second Interval',
    pos=[0,0], height=0.04, color=[1,1,1], wrapWidth=1.2)

# --------------------------
# Size parameters - UPDATED TO 5 BASELINE INTENSITIES FOR ALL CONDITIONS
# --------------------------
BASE_RADIUS = 0.12     # base radius (height units) that will be multiplied by ref value
if attend_visual:
    # UPDATED: 5 baseline intensities for Visual_Only and Congruent
    ref_values = [0.40, 0.475, 0.55, 0.625, 0.70]   # multipliers; actual radius = BASE_RADIUS * ref
    target_modality = 'visual'
else:
    # UPDATED: 5 baseline intensities for Audio_Only with HIGHER amplitudes for better discrimination
    ref_values = [0.40, 0.50, 0.60, 0.70, 0.80]   # amplitude proportions (higher = easier discrimination)
    target_modality = 'audio'

print("Base radius (height units):", BASE_RADIUS)
print("Reference scale values:", ref_values)

# --------------------------
# Staircase creation
# - For visual target: staircases operate on proportion ΔS/S (so staircase values are proportions)
# - For audio target: staircases operate on ΔdB (so staircase values are in dB)
# --------------------------
staircases = []
staircase_info = []
staircase_valid_trials = []

for ref in ref_values:
    if target_modality == 'visual':
        # Staircase values represent proportion ΔS/S
        # Tuned for 5 reference values spanning 0.40-0.70
        if ref <= 0.45:  # lower baselines
            start_val = 0.06
            min_val = 0.006
            step_sizes = [0.02, 0.01, 0.005, 0.002]
        elif ref <= 0.575:  # middle baselines
            start_val = 0.075
            min_val = 0.015
            step_sizes = [0.022, 0.012, 0.006, 0.003]
        else:  # higher baselines
            start_val = 0.08
            min_val = 0.02
            step_sizes = [0.025, 0.015, 0.008, 0.004]
        s = data.StairHandler(startVal=start_val, stepType='lin', stepSizes=step_sizes,
                              minVal=min_val, maxVal=0.5, nTrials=200, nUp=1, nDown=2, applyInitialRule=True)
        unit = 'prop'  # proportion ΔS / S
    else:
        # Audio target staircases in dB - OPTIMIZED for higher amplitude range (0.40-0.80)
        if abs(ref - 0.60) < 1e-6:  # middle intensity
            start_val = 2.5   # 2.5 dB
            min_val = 0.2
            step_sizes = [1.5, 0.8, 0.4, 0.2]
        elif ref <= 0.50:  # lower intensities
            start_val = 3.5
            min_val = 0.3
            step_sizes = [2.0, 1.0, 0.5, 0.25]
        else:  # higher intensities
            start_val = 2.0
            min_val = 0.15
            step_sizes = [1.2, 0.6, 0.3, 0.15]
        s = data.StairHandler(startVal=start_val, stepType='lin', stepSizes=step_sizes,
                              minVal=min_val, maxVal=15.0, nTrials=200, nUp=1, nDown=2, applyInitialRule=True)
        unit = 'dB'
    staircases.append(s)
    staircase_info.append({'reference': ref, 'staircase': s, 'unit': unit})
    staircase_valid_trials.append(0)

print("Staircases set up.")

# --------------------------
# CSV logging fields - UPDATED TO INCLUDE INTENSITY
# --------------------------
csv_fields = ['participant','condition','trial','target_modality','reference_scale','base_radius',
              'staircase_unit','staircase_value','DeltaUsed_radius','DeltaUsed_dB',
              'Interval1_Size','Interval2_Size','Interval1_AudioAmp','Interval2_AudioAmp',
              'Interval1_AudioIntensity','Interval2_AudioIntensity',  # NEW FIELDS
              'StrongerInInterval2','response','correct','rt','staircase_reversals','valid_trial','timestamp']

with open(filename + '.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=csv_fields)
    writer.writeheader()

# --------------------------
# Calibration (audio)
# --------------------------
if expInfo['run_calibration'] and is_audio:
    cal_text = visual.TextStim(win, pos=[0,0.2], height=0.035, wrapWidth=1.5, color='white',
                               text="AUDIO CALIBRATION\n\n(Don't worry, we're not testing your speakers' patience... yet.)\n\nPress SPACE to play test tones.")
    cal_text.draw(); win.flip()
    event.waitKeys(keyList=['space'])
    test_volumes = [0.15, 0.25, 0.4, 0.6]
    for i,v in enumerate(test_volumes):
        msg = visual.TextStim(win, text=f"Tone {i+1}/{len(test_volumes)}\nVolume {v:.2f}\n\n(If your dog starts howling, it's working correctly.)", height=0.035)
        msg.draw(); win.flip()
        t = sound.Sound(value=440, secs=0.6, volume=v)
        t.play(); core.wait(0.8); t.stop()
        core.wait(0.2)
    cont = visual.TextStim(win, text="Audio calibration complete.\n\nYour ears have been warned.\n\nPress SPACE to continue", height=0.04)
    cont.draw(); win.flip(); event.waitKeys(keyList=['space'])

# --------------------------
# Instructions - WITTY AND CONDITION-SPECIFIC
# --------------------------
if condition == 'Visual_Only':
    instr_text = """VISUAL SIZE DISCRIMINATION

Your mission (should you choose to accept it):
Judge which WHITE CIRCLE was LARGER.

You'll see two circles, one after another.
Some differences are obvious. Some require Jedi-level focus.

Remember:
• Trust your eyes
• There's no trick - one really IS bigger
• When in doubt, trust your gut (it's smarter than you think)

Press 1 for FIRST interval
Press 2 for SECOND interval

Ready to become a circle-judging expert?
Press SPACE to start practice trials."""

elif condition == 'Audio_Only':
    instr_text = """AUDIO INTENSITY DISCRIMINATION

Your mission: Judge which TONE was LOUDER.

You'll hear two tones, one after another.
(Yes, they'll sound annoyingly similar. That's the point.)

Fun fact: Your ears can detect intensity differences 
smaller than the thickness of a single hair cell. Let's test that.

Remember:
• Focus on volume, not pitch (both are 440 Hz)
• Some differences are subtle - concentrate!
• Trust your auditory cortex

Press 1 for FIRST interval
Press 2 for SECOND interval

Put on your listening ears (not your judging ears).
Press SPACE to start practice trials."""

else:  # Congruent
    instr_text = """MULTIMODAL SIZE DISCRIMINATION

Your mission: Judge which CIRCLE was LARGER in area.

Here's the twist:
• You'll SEE a white circle
• You'll HEAR a tone simultaneously

Focus primarily on the VISUAL SIZE.
The audio is a helpful cue (not a distraction, we promise).

Think of it like this:
The sound whispers hints while your eyes do the real work.
Sometimes they agree. Sometimes one is just being dramatic.

Press 1 for FIRST interval
Press 2 for SECOND interval

Ready to test your multimodal integration?
Press SPACE to start practice trials."""

instructions = visual.TextStim(win, text=instr_text, height=0.032, wrapWidth=1.6, color='white')
instructions.draw()
win.flip()
event.waitKeys(keyList=['space'])

# --------------------------
# Practice trials (size)
# --------------------------
practice_text = visual.TextStim(win, 
    text="PRACTICE ROUND\n\n5 easy trials to warm up\n(We're being nice. For now.)\n\nPress SPACE to begin", 
    height=0.035)
practice_text.draw(); win.flip(); event.waitKeys(keyList=['space'])

for p in range(5):
    if target_modality == 'visual':
        ref_scale = 0.475  # Use middle reference for practice
        delta_prop = 0.20
        delta_radius = BASE_RADIUS * ref_scale * delta_prop
    else:
        ref_scale = 0.60  # Use middle reference for practice
        delta_db = 6.0

    stronger_in_interval2 = random.choice([True, False])

    # set intervals
    if target_modality == 'visual':
        ref_radius = BASE_RADIUS * ref_scale
        if stronger_in_interval2:
            i1_radius = ref_radius
            i2_radius = ref_radius + delta_radius
        else:
            i1_radius = ref_radius + delta_radius
            i2_radius = ref_radius
    else:  # audio practice: NO VISUAL CIRCLES
        i1_radius = i2_radius = None

    # audio mapping for practice
    if is_audio:
        if target_modality == 'audio':
            ref_amp = max(0.02, ref_scale)
            if stronger_in_interval2:
                i1_amp = ref_amp
                i2_amp = ref_amp * (10.0 ** (delta_db / 20.0))
            else:
                i1_amp = ref_amp * (10.0 ** (delta_db / 20.0))
                i2_amp = ref_amp
            i1_intensity = i1_amp ** 2
            i2_intensity = i2_amp ** 2
        else:
            # Congruent: map amplitude from visual size with WIDER range for audible differences
            min_amp, max_amp = 0.1, 0.8
            min_radius = BASE_RADIUS * 0.40  # Updated to match new ref_values range
            max_radius = BASE_RADIUS * 0.70 * 1.3  # Updated to match new ref_values range
            i1_amp = min_amp + (i1_radius - min_radius) / (max_radius - min_radius) * (max_amp - min_amp)
            i2_amp = min_amp + (i2_radius - min_radius) / (max_radius - min_radius) * (max_amp - min_amp)
            i1_amp = np.clip(i1_amp, min_amp, max_amp)
            i2_amp = np.clip(i2_amp, min_amp, max_amp)
            i1_intensity = i1_amp ** 2
            i2_intensity = i2_amp ** 2
    else:
        i1_amp = i2_amp = None
        i1_intensity = i2_intensity = None

    # show trial (practice)
    fixation.draw(); win.flip(); core.wait(0.4)
    
    # Interval 1
    if i1_radius is not None:
        central_patch.radius = i1_radius
        central_patch.draw()
    interval1_label.draw(); win.flip()
    if is_audio and i1_amp is not None:
        snd = sound.Sound(value=440, secs=0.6, volume=min(i1_amp,1.0)); snd.play(); core.wait(0.7); snd.stop()
    else:
        core.wait(0.7)

    win.flip(); core.wait(0.4)

    # Interval 2
    if i2_radius is not None:
        central_patch.radius = i2_radius
        central_patch.draw()
    interval2_label.draw(); win.flip()
    if is_audio and i2_amp is not None:
        snd2 = sound.Sound(value=440, secs=0.6, volume=min(i2_amp,1.0)); snd2.play(); core.wait(0.7); snd2.stop()
    else:
        core.wait(0.7)

    # response + feedback
    response_prompt.draw(); win.flip()
    keys = event.waitKeys(keyList=['1','num_1','2','num_2','escape'])
    if 'escape' in keys:
        win.close(); core.quit()
    key = keys[0]
    if key == 'num_1': key = '1'
    if key == 'num_2': key = '2'
    correct = (key == '2' and stronger_in_interval2) or (key == '1' and not stronger_in_interval2)
    fb = visual.TextStim(win, text=("✓ CORRECT\n(Nailed it!)" if correct else "✗ INCORRECT\n(It happens to the best of us)"), 
                        color=[0,1,0] if correct else [1,0,0], height=0.045)
    fb.draw(); win.flip(); core.wait(1.2)

# Ready
ready = visual.TextStim(win, 
    text="Practice complete!\n\nNow the real fun begins.\n(And by fun, we mean 'scientifically rigorous discrimination task')\n\nPress SPACE to start", 
    height=0.035)
ready.draw(); win.flip(); event.waitKeys(keyList=['space'])

# --------------------------
# Main experiment loop
# --------------------------
trial_num = 0
valid_trial_count = 0
clock = core.Clock()
active_staircases = list(range(len(staircases)))

# Calculate total trials based on number of staircases
total_trials = len(staircases) * 40

while active_staircases:
    staircase_idx = random.choice(active_staircases)
    stair = staircases[staircase_idx]
    info = staircase_info[staircase_idx]
    ref_scale = info['reference']
    unit = info['unit']

    # stop condition per-staircase
    if staircase_valid_trials[staircase_idx] >= 40:
        active_staircases.remove(staircase_idx)
        print(f"Staircase for ref {ref_scale} completed: {staircase_valid_trials[staircase_idx]} valid trials")
        continue

    stair_val = next(stair, None)
    if stair_val is None:
        print(f"Stair exhausted for ref {ref_scale} (valid {staircase_valid_trials[staircase_idx]})")
        active_staircases.remove(staircase_idx)
        continue

    trial_num += 1
    stronger_in_interval2 = random.choice([True, False])

    # Initialize delta values
    Delta_radius = None
    delta_db = None

    # For visual-target staircases, stair_val is proportion (ΔS/S)
    if unit == 'prop':
        delta_prop = float(stair_val)
        ref_radius = BASE_RADIUS * ref_scale
        Delta_radius = delta_prop * ref_radius
        if stronger_in_interval2:
            i1_radius = ref_radius
            i2_radius = ref_radius + Delta_radius
        else:
            i1_radius = ref_radius + Delta_radius
            i2_radius = ref_radius
        
        # audio mapping for Congruent condition
        if is_audio and is_congruent:
            min_amp, max_amp = 0.1, 0.8
            min_radius = BASE_RADIUS * 0.45
            max_radius = BASE_RADIUS * 0.65 * 1.3
            i1_amp = min_amp + (i1_radius - min_radius) / (max_radius - min_radius) * (max_amp - min_amp)
            i2_amp = min_amp + (i2_radius - min_radius) / (max_radius - min_radius) * (max_amp - min_amp)
            i1_amp = np.clip(i1_amp, min_amp, max_amp)
            i2_amp = np.clip(i2_amp, min_amp, max_amp)
            i1_intensity = i1_amp ** 2
            i2_intensity = i2_amp ** 2
        else:
            i1_amp = i2_amp = None
            i1_intensity = i2_intensity = None

        staircase_value_logged = delta_prop

    else:
        # unit == 'dB' for audio-target staircases
        delta_db = float(stair_val)
        ref_amp = max(0.02, ref_scale)
        if stronger_in_interval2:
            i1_amp = ref_amp
            i2_amp = ref_amp * (10.0 ** (delta_db / 20.0))
        else:
            i1_amp = ref_amp * (10.0 ** (delta_db / 20.0))
            i2_amp = ref_amp
        
        # Calculate intensities (I = A²)
        i1_intensity = i1_amp ** 2
        i2_intensity = i2_amp ** 2
        
        # NO VISUAL CIRCLES for Audio_Only
        i1_radius = i2_radius = None
        
        staircase_value_logged = delta_db

    # Present trial
    fixation.draw(); win.flip(); core.wait(0.5)

    # Interval 1
    if i1_radius is not None:
        central_patch.radius = i1_radius
        central_patch.draw()
    interval1_label.draw(); win.flip()
    if is_audio and i1_amp is not None:
        tone = sound.Sound(value=440, secs=0.6, volume=min(i1_amp, 1.0))
        tone.play(); core.wait(0.7); tone.stop()
    else:
        core.wait(0.7)

    win.flip(); core.wait(0.5)

    # Interval 2
    if i2_radius is not None:
        central_patch.radius = i2_radius
        central_patch.draw()
    interval2_label.draw(); win.flip()
    if is_audio and i2_amp is not None:
        tone2 = sound.Sound(value=440, secs=0.6, volume=min(i2_amp, 1.0))
        tone2.play(); core.wait(0.7); tone2.stop()
    else:
        core.wait(0.7)

    # Response screen
    progress = visual.TextStim(win, text=f"Valid trials: {valid_trial_count}/{total_trials}", 
                              pos=[0,-0.35], height=0.025, color=[0.6,0.6,0.6])
    response_prompt.draw(); progress.draw(); win.flip()
    clock.reset()
    keys = event.waitKeys(maxWait=3.0, keyList=['1','num_1','2','num_2','escape'], timeStamped=clock)

    if keys:
        key, rt = keys[0]
        if key == 'escape':
            win.close(); core.quit()
        if key == 'num_1': key = '1'
        if key == 'num_2': key = '2'
        correct_bool = (key == '2' and stronger_in_interval2) or (key == '1' and not stronger_in_interval2)
        stair.addResponse(int(correct_bool))
        staircase_valid_trials[staircase_idx] += 1
        valid_trial_count += 1
        is_valid = True
        correct_out = int(correct_bool)
        print(f"T{trial_num:3d} | Ref:{ref_scale:.3f} | unit:{unit} val:{staircase_value_logged:.3f} | Resp:{key} | Corr:{correct_out} | Valid:{staircase_valid_trials[staircase_idx]}")
    else:
        key = 'no_response'; rt = None; correct_out = 'NA'; is_valid = False
        print(f"T{trial_num:3d} | Ref:{ref_scale:.3f} | SKIPPED (no response)")

    # Log trial
    with open(filename + '.csv', 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writerow({
            'participant': expInfo['participant'],
            'condition': condition,
            'trial': trial_num,
            'target_modality': target_modality,
            'reference_scale': ref_scale,
            'base_radius': BASE_RADIUS,
            'staircase_unit': unit,
            'staircase_value': staircase_value_logged,
            'DeltaUsed_radius': Delta_radius if Delta_radius is not None else '',
            'DeltaUsed_dB': delta_db if delta_db is not None else '',
            'Interval1_Size': i1_radius if i1_radius is not None else '',
            'Interval2_Size': i2_radius if i2_radius is not None else '',
            'Interval1_AudioAmp': i1_amp if i1_amp is not None else '',
            'Interval2_AudioAmp': i2_amp if i2_amp is not None else '',
            'Interval1_AudioIntensity': i1_intensity if i1_intensity is not None else '',
            'Interval2_AudioIntensity': i2_intensity if i2_intensity is not None else '',
            'StrongerInInterval2': stronger_in_interval2,
            'response': key,
            'correct': correct_out,
            'rt': rt,
            'staircase_reversals': len(stair.reversalIntensities),
            'valid_trial': is_valid,
            'timestamp': core.getTime()
        })

    # ITI
    win.flip(); core.wait(random.uniform(0.4,0.7))

    # break
    if valid_trial_count % 50 == 0 and valid_trial_count > 0 and active_staircases:
        break_text = visual.TextStim(win, 
            text=f"Break time!\n\n(Your brain has earned it)\n\nCompleted {valid_trial_count}/{total_trials} valid trials\n\nStretch, breathe, question your life choices.\n\nPress SPACE when ready to continue.", 
            height=0.035)
        break_text.draw(); win.flip(); event.waitKeys(keyList=['space'])
        if is_visual:
            win.flip(); core.wait(2.0)

# --------------------------
# Analysis: compute thresholds & Weber fractions
# FIXED: Proper intensity-based calculation for audio
# --------------------------
print("\n\n" + "="*60)
print(f"=== {condition} RESULTS ===")
print("="*60)

results_text = f"{condition}\n\n"

for idx, info in enumerate(staircase_info):
    ref_scale = info['reference']
    stair = info['staircase']
    unit = info['unit']
    reversals = stair.reversalIntensities
    nrev = len(reversals)

    if nrev >= 6:
        last6 = reversals[-6:]
        thresh = np.mean(last6)
        thresh_std = np.std(last6)
        used_revs = last6
    elif nrev >= 3:
        last3 = reversals[-3:]
        thresh = np.mean(last3)
        thresh_std = np.std(last3)
        used_revs = last3
        print(f"  ⚠️ WARNING: Only {nrev} reversals for ref {ref_scale} (need 6+).")
    else:
        thresh = np.mean(reversals) if reversals else 0
        thresh_std = np.std(reversals) if reversals else 0
        used_revs = reversals
        print(f"  ⚠️ WARNING: Very few reversals ({nrev}) for ref {ref_scale} - UNRELIABLE.")

    if unit == 'prop':
        # threshold is proportion ΔS/S -> that's the Weber fraction directly
        weber_frac = thresh
        jnd_physical = weber_frac * (BASE_RADIUS * ref_scale)
        print(f"\nRef scale: {ref_scale:.3f} | unit: proportion")
        print(f"  Threshold (ΔS/S): {thresh:.4f} ± {thresh_std:.4f}")
        print(f"  JND physical radius: {jnd_physical:.4f} (height units)")
        print(f"  Weber fraction: {weber_frac:.4f}")
    else:
        # unit == 'dB' threshold in dB
        # FIXED: Proper intensity-based Weber fraction calculation
        amp_ratio = 10.0 ** (thresh / 20.0)
        intensity_ratio = amp_ratio ** 2  # I₂/I₁ = (A₂/A₁)²
        weber_frac = intensity_ratio - 1.0  # (I₂ - I₁) / I₁
        
        print(f"\nRef scale: {ref_scale:.3f} | unit: dB")
        print(f"  Threshold (Δ dB): {thresh:.3f} dB ± {thresh_std:.3f}")
        print(f"  Amplitude ratio at threshold: {amp_ratio:.3f}x")
        print(f"  Intensity ratio at threshold: {intensity_ratio:.3f}x")
        print(f"  Weber fraction (ΔI/I): {weber_frac:.4f}")

    print(f"  Reversals total: {nrev} | used: {[f'{v:.3f}' for v in used_revs]}")

    results_text += f"Ref {ref_scale:.2f} (unit={unit}): thresh={thresh:.4f}, weber={weber_frac:.4f}\n"

print("="*60)

# Final summary on screen
end_msg = visual.TextStim(win, 
    text="Experiment complete!\n\n(You survived!)\n\nYour contribution to science is noted and appreciated.\n\nThank you!", 
    height=0.04)
end_msg.draw(); win.flip(); core.wait(4.0)

win.close()
core.quit()