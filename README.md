# VFD from scratch

A personal project where I simulate a variable frequency drive (VFD) step by step, from the grid to the motor. It is made for educational purposes, to understand how each part works.

A VFD controls the speed of an electric motor by changing the frequency and voltage it is fed with. It has three parts:

1. The **rectifier** turns the AC from the grid into DC.
2. The **inverter** turns the DC back into AC, with a frequency I choose.
3. The **motor** runs on that AC. A higher frequency gives a higher speed.

So far, the rectifier (Phase 1) and the inverter (Phase 2) are finished. The motor (Phase 3) has a first simple model. Everything is simulated, so there is no hardware.

![The app with the rectifier page open](images/app.png)

*The app shows each circuit, its curves and the matching LTspice results. It has one page for each phase, and one with all the results.*

## The starting point: the Finnish grid

The drive is fed from the Finnish grid, which has three phases, a frequency of 50 Hz and a phase voltage of 230 V.

The 230 V is not the peak of the sine but its RMS value: the DC voltage that would give the same average power in a resistor.

$$V_{RMS} = \sqrt{\frac{1}{T} \int_0^T v(t)^2 dt} = \frac{V_{peak}}{\sqrt{2}}$$

This gives the peak voltage and the angular frequency:

$$V_{peak} = \sqrt{2} \cdot 230 \approx 325 \text{ V}$$

$$\omega = 2 \pi \cdot 50 \approx 314 \text{ rad/s}$$

One phase, measured to neutral, is therefore

$$v(t) = 325 \sin(314t) \text{ V}$$

The other two phases look the same, but are shifted 120° and 240°. In the simulations, each phase also has a 0.5 Ω resistor as an approximate grid impedance.

## Phase 1: Rectifier

I compared three rectifiers with four capacitor sizes each (100, 470, 1000 and 4700 µF) and a 100 Ω load. My target was a voltage ripple of at most 5%:

$$\text{Ripple} = \frac{V_{max} - V_{min}}{V_{avg}}$$

### Half-wave

| Circuit | Voltage and diode current |
| --- | --- |
| ![Half-wave rectifier circuit](images/circuit_halfwave.png) | ![Half-wave rectifier voltage and diode current](python/analysis/rectifier/figures/halfwave.png) |

**Not good.** It is the simplest circuit, but the capacitor is only charged once per grid period. It needs 4700 µF, and the diode gets a peak of 40 A.

### Single-phase bridge

| Circuit | Voltage and diode current |
| --- | --- |
| ![Single-phase bridge circuit](images/circuit_bridge.png) | ![Single-phase bridge voltage and diode current](python/analysis/rectifier/figures/bridge.png) |

**Better.** It charges the capacitor twice per period, so the ripple is about half. Of the sizes I tested, it still needs 4700 µF to get below 5%.

### Six-pulse

| Circuit | Voltage and diode current |
| --- | --- |
| ![Six-pulse rectifier circuit](images/circuit_sixpulse.png) | ![Six-pulse rectifier voltage and diode current](python/analysis/rectifier/figures/sixpulse.png) |

**My choice.** It uses all three phases and charges the capacitor six times per period. A capacitor ten times smaller is enough, and it also gives a higher DC voltage.

### Comparison

| Ripple | Peak current in one diode |
| --- | --- |
| ![Ripple of the three rectifiers](python/analysis/rectifier/figures/comparison_ripple.png) | ![Diode peak current of the three rectifiers](python/analysis/rectifier/figures/comparison_peak_current.png) |

The smallest tested capacitor that meets the target for each circuit:

| Rectifier | Capacitor | Ripple | Average voltage | Peak diode current |
| --- | --- | --- | --- | --- |
| Half-wave | 4700 µF | 3.8% | 303 V | 40.2 A |
| Single-phase bridge | 4700 µF | 1.8% | 310 V | 25.7 A |
| **Six-pulse** | **470 µF** | **3.9%** | **542 V** | **16.6 A** |

## Phase 2: Inverter

The rectifier gives 542 V DC, but a motor needs three-phase AC. The inverter makes it with switches that can only do two things: connect the output to 542 V or to 0 V.

I built it in three steps:

| Step | What is new | What comes out |
| --- | --- | --- |
| 1 | Two switches with a fixed duty cycle | DC with a voltage I choose |
| 2 | The duty cycle follows a sine | AC in one phase, on top of a DC part |
| 3 | Three of these circuits together | Three-phase AC without the DC part |

In all three steps, the load is a 10 mH coil and a 20 Ω resistor per phase.

### Step 1: Fixed duty cycle

The two switches S1 and S2 take turns, 5000 times per second. The duty cycle $D$ is the share of the time that the output is connected to 542 V. It decides the average voltage:

$$V_{avg} = D \cdot 542 \text{ V}$$

| Step 1: circuit | Step 1: voltage and current |
| --- | --- |
| ![Step 1 circuit, a half-bridge with a fixed duty cycle](images/circuit_halfbridge.png) | ![Step 1 output voltage and load current for three duty cycles](python/analysis/inverter/figures/readme_step1.png) |

**What the graph shows:** A longer pulse gives a higher average voltage. The voltage jumps between 0 and 542 V, but the coil smooths the current, so it only ripples around its average.

**Good for learning, but not for a motor.** The output is still DC.

### Step 2: The duty cycle follows a sine

If the duty cycle changes like a sine, the average voltage does too. This is called sine PWM (pulse width modulation). The circuit compares a 25 Hz sine with a fast triangle wave:

![How the control sine and the triangle become voltage pulses](python/analysis/inverter/figures/readme_pwm.png)

*The principle of sine PWM. The triangle is drawn at only 500 Hz here, so that the pulses can be seen.*

The circuit is the same as in step 1. Only the control signals are different, and the triangle runs at 5 kHz.

| Step 2: circuit | Step 2: voltage and current |
| --- | --- |
| ![Step 2 circuit, a half-bridge with sine PWM](images/circuit_halfbridge_sine.png) | ![Step 2 output voltage and load current with sine PWM](python/analysis/inverter/figures/readme_step2.png) |

**What the graph shows:** The average of the pulses is now a 25 Hz sine, and the current follows it.

**Almost there.** The current swings around 13.5 A instead of zero, and it is only one phase.

### Step 3: Three phases

The final inverter has three of the circuits from step 2, one for each phase. Their control sines are shifted 120° from each other.

![Step 3 circuit, the three-phase inverter](images/circuit_threephase.png)

*Step 3: the three-phase inverter. Wires with the same blue label are connected.*

| Step 3: voltage between two outputs | Step 3: current in each phase |
| --- | --- |
| ![Step 3 voltage between outputs A and B](python/analysis/inverter/figures/readme_step3_voltage.png) | ![Step 3 currents in the three phases](python/analysis/inverter/figures/readme_step3_current.png) |

**What the graphs show:** All three outputs have the same DC part, so it cancels between them. The result is three sine currents that swing around zero.

**My choice.** This is what a motor needs.

### Choosing the switching frequency

The step 3 inverter was simulated with five switching frequencies. Total harmonic distortion (THD) tells how much the current differs from a perfect sine, where 0% is perfect.

| Distortion of the current | How often one switch turns on |
| --- | --- |
| ![THD for five switching frequencies](python/analysis/inverter/figures/readme_thd.png) | ![Turn-ons per second for five switching frequencies](python/analysis/inverter/figures/readme_turn_ons.png) |

Faster switching gives a cleaner current, but real switches get hotter every time they switch. I chose **4 kHz**, the lowest frequency I tested that stays below my 5% target.

## Phase 3: Motor

The motor is an induction motor, modelled in Simulink. I started with a simple model that shows how the speed follows the frequency.

The inverter sends AC to the coils in the motor, which creates a rotating magnetic field. The field pulls the rotor (the part that turns) around with it. The whole model is built on one idea: **the more the rotor lags behind the field, the harder it is pulled.**

$$T_{motor} = k \cdot (\omega_{field} - \omega_{motor})$$

$$\frac{d\omega_{motor}}{dt} = \frac{T_{motor} - T_{load}}{J}$$

Here $T$ is torque, $\omega$ is speed and $J$ is the inertia, which tells how hard the rotor is to speed up.

### The model

![Block diagram of the motor model with numbered blocks](python/analysis/motor/figures/readme_model.png)

*The blocks in the Simulink model. The signal goes from block 1 to block 10.*

| Block | What it does | What it is in real life |
| --- | --- | --- |
| 1. Frequency | Rises by 25 Hz per second | The inverter starts the motor gently |
| 2. Stop at end frequency | Holds the frequency at 25 Hz | The speed ordered from the inverter |
| 3. Field speed | Turns the frequency into the speed of the field, in rad/s | The coils in the motor. With 2 pole pairs, the field turns half a revolution per period |
| 4. Lag | Field speed minus motor speed | The slip. Without it, there is no torque |
| 5. Torque | Multiplies the lag by $k$ | The pull from the field on the rotor |
| 6. Load | 0 Nm at first, 10 Nm after 2 seconds | What the motor drives, for example a conveyor belt |
| 7. Torque left over | Motor torque minus load | What is left to change the speed |
| 8. Acceleration | Divides by the inertia $J$ | A heavy rotor changes speed slowly |
| 9. Motor speed | Adds up the acceleration over time | The speed of the shaft |
| 10. To rpm | Converts rad/s to revolutions per minute | Only makes the result easier to read |

The wire from block 9 back to block 4 is the feedback. It lets the model compare the motor with the field all the time.

### Where the values come from

The motor is a 4 kW, 400 V, 50 Hz motor with 4 poles and a rated speed of 1430 rpm. At full load, it gives

$$T = \frac{P}{\omega} = \frac{4000}{149.7} \approx 26.7 \text{ Nm}$$

The field then turns at 1500 rpm, so the lag is 70 rpm, or 7.33 rad/s. This gives

$$k = \frac{26.7}{7.33} \approx 3.64 \text{ Nm per rad/s}$$

The inertia is $J = 0.0131 \text{ kg m}^2$.

### The result

![Speed and torque of the motor over three seconds](python/analysis/motor/figures/readme_speed.png)

*The speed and torque of the motor. The load comes on after 2 seconds.*

- **0 to 1 s:** The frequency rises and the motor follows. It needs only about 1 Nm to speed up.
- **1 to 2 s:** The motor turns as fast as the field, 750 rpm. There is no load, so it needs no torque.
- **After 2 s:** The load slows the motor down until the lag gives 10 Nm. The motor then stays at 724 rpm.

**A good start.** It shows why an induction motor slows down a little under load. The next step is a more detailed model that also has voltages and currents.

### The motor in the app

The motor page in the app uses the same formulas as the Simulink model. It shows:

- the whole model, drawn from the Simulink file
- the motor turning in slow motion, with an arrow for the field and a mark on the rotor
- the speed and torque, drawn while the motor turns

The load can be 0 or 10 Nm, the same two cases as in Simulink. When the 10 Nm load comes on, the rotor can be seen falling behind the field.

![The app with the motor page open](images/app_motor.png)

*The motor page, 2.6 seconds into the simulation.*

## Checking the results

Every circuit in Phase 1 and 2 is simulated in LTspice and calculated again in Python. These are the values for my chosen design:

| Value | LTspice | Python |
| --- | --- | --- |
| DC voltage | 541.6 V | 541.7 V |
| Voltage ripple | 3.9% | 3.9% |
| Peak current in one diode | 16.6 A | 16.6 A |
| Inverter voltage between two outputs, amplitude | 374.4 V | 374.8 V |
| Inverter current, amplitude | 10.77 A | 10.79 A |
| THD at 4 kHz | 4.0% | 4.0% |

The tests compare Python with all 23 LTspice results and the two motor speeds from Simulink. The rectifier values are within 0.5% and the inverter values within 1%, except the THD, which is within 0.1 percentage points. The motor speeds are the same with one decimal.

The motor speed from Simulink is compared with a calculation by hand. Without load, the motor turns as fast as the field:

$$n = \frac{60 \cdot f}{p} = \frac{60 \cdot 25}{2} = 750 \text{ rpm}$$

Here $f$ is the frequency and $p$ is the number of pole pairs. With load, the motor lags behind until its torque is as strong as the load. The lag is then the load divided by $k$, and $30/\pi$ turns it from rad/s into rpm:

$$n = 750 - \frac{10}{3.644} \cdot \frac{30}{\pi} \approx 723.8 \text{ rpm}$$

The same calculation is in part 6 of `3-motor/build_motor_model.m`. The results agree:

| Motor speed at 25 Hz | Simulink | By hand |
| --- | --- | --- |
| Without load | 750.0 rpm | 750.0 rpm |
| With 10 Nm load | 723.8 rpm | 723.8 rpm |

## Simplifications

- The switches are nearly ideal, so heat and switching losses are not simulated.
- The three stages are not connected yet. The inverter runs from a constant 542 V source, which is the average voltage from the rectifier.
- The capacitor is chosen for a 100 Ω load, which is about 2.9 kW. A heavier load gives more ripple, so the capacitor has to be checked again when the motor is connected.
- The load of the inverter is a coil and a resistor, not a motor.
- The output frequency of the inverter is fixed at 25 Hz in the simulations.
- The motor model gets only the frequency from the inverter, not the voltage pulses. It assumes that the voltage follows the frequency, so that the field is always equally strong.
- For that, this motor needs 200 V RMS at 25 Hz. The inverter now gives 265 V, so its control sine has to be made smaller before the motor is connected.
- The motor model has no currents, losses or friction. It is only valid for a small lag, up to about full load.

## Tools

| Tool | Used for |
| --- | --- |
| LTspice | Circuit simulations and measurements |
| Python with NumPy | A second calculation of every circuit |
| pandas and Matplotlib | Reading results and making the graphs |
| PyQt6 | The desktop app |
| MATLAB and Simulink | The motor model |

## Project structure

```
1-rectifier/
    ltspice/        the three rectifier circuits
    data/           results from LTspice
    log/            LTspice logs and value tables
2-inverter/
    ltspice/        the three inverter circuits
    data/           results from LTspice
    log/            LTspice logs and value tables
3-motor/
    build_motor_model.m         builds and runs the motor model
    simple_motor.slx            the motor model in Simulink
    data/                       results from Simulink
    build_full_motor_model.m    a more detailed model, not finished
    motor_model.slx             the same detailed model in Simulink
python/
    vfd_app.py      starts the app
    app/            the window, with one folder per page
    models/         the calculations
    analysis/       scripts that make the graphs above
    tests/          compares Python with LTspice and Simulink
images/             pictures of the circuits and the app
```

## How to run it

You need Python 3.10 or newer.

```
cd python
python -m pip install -r requirements.txt
python vfd_app.py
```

To run the tests, from the same folder:

```
python tests/test_rectifier.py
python tests/test_inverter.py
python tests/test_motor.py
python tests/test_schematic.py
```

To run a simulation yourself, open one of the `.asc` files in LTspice.

To run the motor model, open `3-motor/build_motor_model.m` in MATLAB with Simulink and press Run.

## Roadmap

- [x] **Phase 1:** Compare rectifiers and choose the capacitor
- [x] **Phase 2:** Build the inverter and choose the switching frequency
- [x] **Phase 3, step 1:** Build a simple motor model in Simulink and see how its speed follows the frequency
- [ ] **Phase 3, step 2:** Build a more detailed motor model with voltages and currents

## Work in progress

This project is not finished. At the moment, I am designing a more detailed motor model in Simulink, with voltages and currents. After that, I plan to connect the motor to the voltage pulses from the inverter.
