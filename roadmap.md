EEG & BCI Learning Roadmap
Duration: 10 Days
 Level: Absolute Beginner to Intermediate
 Goal: Build a strong theoretical and practical foundation in EEG and Brain–Computer Interfaces from scratch.

Day 1 – Absolute Beginner Foundations
Objective: Understand what EEG is and why it works, with no prior neuroscience or signal processing knowledge.
Topics Covered:
Introduction to the human brain and neurons


Difference between action potentials and postsynaptic potentials


Neurophysiology basics of EEG signal generation


Why EEG measures synchronized cortical activity


Difference between EEG, ECG, and EMG


Non-invasive vs invasive brain recording methods


Basic signal concepts: time and amplitude


Outcome:
 Ability to explain what EEG measures and why it is possible to record brain activity from the scalp.

Text:
EEG & BCI Learning Roadmap
This text marks Episode 1 of a learning roadmap designed to take you from the very basics of EEG theory all the way to the foundational concepts behind Brain–Computer Interfaces (BCIs). The journey starts with simple ideas and gradually builds toward practical understanding, without assuming any background in neuroscience, engineering, or signal processing.
The human brain is one of the most complex systems we know, yet it is built from surprisingly simple elements. At its core, the brain is made of billions of tiny cells called neurons. These neurons are constantly communicating with one another, forming vast networks that allow us to think, move, feel, and perceive the world around us. Although each neuron is extremely small, the collective behavior of many neurons working together produces signals that can be measured and studied.
Neurons communicate using electrical signals. When a neuron becomes active, electricity flows through it and influences other neurons connected to it. There are two important types of electrical activity involved in this process. The first is called an action potential, which is a very fast electrical pulse that travels along a neuron. These pulses are brief and precise, but they are also too small and too quick to be detected outside the brain. The second type is called a postsynaptic potential. This is a slower change in electrical voltage that occurs when a neuron receives input from another neuron. These slower signals last longer and, more importantly, can add up when many neurons are active at the same time.
This distinction is essential for understanding EEG. Electroencephalography does not record individual neurons firing or single thoughts happening in the brain. Instead, it measures the combined effect of many postsynaptic potentials occurring together. Most of these signals come from neurons located in the outer layer of the brain, known as the cerebral cortex. Many cortical neurons are arranged in a similar orientation, which means their electrical activity tends to align rather than cancel out. When large groups of these neurons activate in a coordinated way, their tiny electrical signals sum together and create voltage changes that spread through the brain tissue, the skull, and the scalp.
EEG works precisely because of this synchronization. If neurons were all active at random times, their signals would cancel each other out and nothing meaningful could be measured. But when many neurons act together, especially in rhythmic patterns, their activity becomes strong enough to be detected by sensors placed on the surface of the head. For this reason, EEG is particularly good at capturing general brain states, such as attention, relaxation, or mental effort, rather than pinpointing exact locations or single neural events.
EEG is part of a broader family of techniques that measure electrical signals from the body. Electrocardiography (ECG) records electrical activity from the heart, while electromyography (EMG) records electrical activity from muscles. All of these techniques rely on the same basic principle: electrical activity inside the body creates voltage differences that can be measured on the skin. What makes EEG unique is that brain signals are typically weaker and more complex, reflecting the collective behavior of many interconnected neurons rather than a single repetitive rhythm like a heartbeat.
There are different ways to record brain activity, which can be divided into invasive and non-invasive methods. In invasive recordings, electrodes are placed directly on or inside the brain, requiring surgery but providing very detailed signals. In non-invasive recordings, sensors remain outside the body. EEG belongs to this second group. It is safe, painless, and practical, which is why it is widely used in research, education, and BCI development.
At its most basic level, an EEG recording is simply a signal that changes over time. If you visualize it on a graph, the horizontal axis represents time, while the vertical axis represents the strength of the electrical signal. Everything that comes later in this roadmap—brain waves, frequency bands, filtering, feature extraction, and eventually BCI control—builds on this simple idea.
By the end of this first episode, the goal is understanding, not complexity. You should have a clear mental picture of what EEG measures, why it is possible to record brain activity from the scalp, and why synchronized neural activity is the key that makes EEG work. In the next episodes, this theoretical foundation will gradually evolve into practical tools, leading step by step toward the basics of the brain–computer interfaces and real-world applications.

Day 2 – EEG History and Brain Anatomy
Objective: Learn the origins of EEG and identify where EEG signals originate in the brain.
Topics Covered:
History of EEG


Hans Berger and discovery of alpha waves


Early EEG research


Jacques Vidal and the origin of BCI


Brain anatomy


Frontal, Parietal, Temporal, and Occipital lobes


Motor cortex and sensory cortex


Functional localization of brain activity


10–20 international electrode placement system


Electrode naming conventions


Left vs right hemisphere


Volume conduction


Effect of skull, cerebrospinal fluid, and scalp


Spatial smearing of EEG signals


EEG referencing basics



Outcome:
 Understanding of how brain regions relate to EEG signals and BCI tasks.

Text:
This text marks Episode 2 of a learning roadmap designed to take you from the very basics of EEG theory all the way to the foundational concepts behind Brain–Computer Interfaces (BCIs). The journey starts with simple ideas and gradually builds toward practical understanding, without assuming any background in neuroscience, engineering, or signal processing.

In the first episode, we explored what EEG is and why it is possible to measure brain activity from the scalp. Now, we take a step back in time to understand how this discovery happened and how it eventually led to the idea of brain–computer interfaces.
The story begins in the early twentieth century with a German psychiatrist named Hans Berger. At a time when the brain was still largely mysterious, Berger became convinced that it might be possible to measure electrical activity directly from the human head. Although scientists already knew that nerves used electricity to communicate, no one had successfully recorded electrical signals from the living human brain without surgery.
After years of experimentation, Berger succeeded in 1924. Using equipment that was extremely primitive compared to modern standards, he recorded electrical signals from the scalp of a human subject. These recordings became the first human electroencephalograms, with a paper titled On the Electroencephalogram of Man,officially published in 1929. Among his most important discoveries was a rhythmic pattern that appeared when a person was relaxed with their eyes closed. He called this pattern the “alpha wave.” Today, alpha waves remain one of the most studied brain rhythms in EEG research.In 1924, after years of dedicated experimentation, Berger successfully recorded electrical signals from the human scalp, using what would now be considered very rudimentary equipment. These recordings marked the creation of the first human electroencephalograms (EEGs). His findings were officially published in a 1929 paper titled "Über das Elektrenkephalogramm des Menschen" (On the Electroencephalogram of Man). A key discovery was a distinct rhythmic pattern that emerged when a subject was relaxed with their eyes closed. Berger named this pattern the "alpha wave," which remains one of the most extensively studied brain rhythms in contemporary EEG research.
Initially, many scientists were skeptical. Early recordings were fragile and easily contaminated by noise. However, as technology improved and other laboratories replicated Berger’s findings, EEG became accepted as a legitimate scientific method. Over the following decades, it played an important role in medicine, particularly in diagnosing epilepsy and studying sleep.
As EEG technology matured, researchers began asking a new question: if we can measure brain activity, could we also use it to communicate with machines?
This idea began to take shape in the 1960s and 1970s. In 1973, Jacques Vidal introduced the term “Brain–Computer Interface.” He proposed that EEG signals could be processed by computers and translated into commands. In his early experiments, participants attempted to control simple graphical objects on a screen using only their brain activity. These systems were extremely limited compared to modern BCIs. Computers were slow, signal processing techniques were basic, and understanding of brain rhythms was still developing. Yet the idea was revolutionary: the brain could become not only an object of study, but a direct interface for communication.
From Berger’s discovery of alpha waves to Vidal’s first BCI experiments, the field evolved from curiosity about brain electricity into the practical possibility of brain-based interaction. But to truly use EEG for neuroscience or BCI, understanding history is not enough. We must also understand where these signals originate and how they are captured.
EEG signals primarily originate in the cerebral cortex, the outer layer of the brain. The cortex is divided into four major lobes: the frontal, parietal, temporal, and occipital lobes. Each lobe has dominant functions. The frontal lobe is associated with planning, decision-making, and voluntary movement. The parietal lobe processes sensory information such as touch and spatial awareness. The temporal lobe is involved in hearing and memory. The occipital lobe is responsible for visual processing.
Within these lobes are more specialized areas. The motor cortex, located in the frontal lobe, controls voluntary movements of the body. The sensory cortex, located in the parietal lobe, processes physical sensations from the body. This organization of specific functions into specific regions is known as functional localization. It is one of the most important principles for EEG and BCI, because it allows us to relate electrode positions on the scalp to underlying brain activity.
To systematically record signals from these regions, electrodes are placed on the scalp using the International 10–20 system. This standardized placement ensures consistency across laboratories and individuals. The name “10–20” refers to the spacing between electrodes, which is based on 10% or 20% intervals of the total head measurements from front to back and left to right.
Electrode names provide anatomical clues. Letters correspond to brain regions: F for frontal, T for temporal, P for parietal, O for occipital, and C for central, which lies near the motor cortex. Numbers indicate hemisphere. Odd numbers correspond to the left hemisphere, and even numbers correspond to the right. Electrodes labeled with “z” are placed along the midline.
This system allows researchers to connect signals to approximate brain regions. For example, electrodes near the occipital region often capture visual-related activity. Electrodes near the central region are especially important in motor imagery BCIs, where imagining movement produces measurable changes in cortical rhythms.
However, EEG signals do not travel directly from a single point in the brain to one electrode. Instead, electrical activity generated by cortical neurons spreads through several layers: brain tissue, cerebrospinal fluid, the skull, and the scalp. This spreading process is known as volume conduction.
The skull plays a major role in this process. It reduces and disperses the electrical signal before it reaches the scalp. As a result, each electrode records activity from a relatively broad area rather than a precise point. This effect is called spatial smearing. It explains why EEG has excellent temporal resolution — detecting changes in milliseconds — but limited spatial resolution compared to invasive recordings placed directly on or inside the brain.
Another critical concept is referencing. EEG does not measure absolute voltage. Every electrode measures the difference in electrical potential between itself and a reference electrode. Because voltage is always relative, the choice of reference influences how the data appears. Some systems use a single common reference electrode. Others use an average reference calculated from all electrodes. Understanding referencing is essential for correctly interpreting EEG patterns and avoiding misinterpretation.
By connecting Berger’s pioneering work, Vidal’s conceptual breakthrough, the anatomical organization of the cortex, and the physical principles of electrode placement and volume conduction, we begin to see the full structure behind EEG. It is not simply a collection of waveforms on a screen. It is a measurement system shaped by history, anatomy, physics, and engineering.
By the end of this episode, you should understand not only where EEG came from, but also where its signals originate in the brain and how electrode placement relates to brain regions and BCI tasks. This understanding forms the bridge between theoretical neuroscience and practical brain–computer interface development.

Day 3 – EEG Hardware and Sampling Theory
Objective: Learn how EEG signals are amplified, digitized, and recorded.
Topics Covered:
EEG hardware components


Electrodes and amplifiers


Impedance and signal quality


Common Mode Rejection Ratio (CMRR)


Analog-to-Digital Conversion


ADC resolution


Sampling theory


Sampling rate


Nyquist theorem


Aliasing


Outcome:
 Understanding of how raw brain signals become digital EEG data.

Text:
Up to now, we’ve talked about EEG as a signal: brain activity that can be measured from the scalp using electrodes placed in standardized locations. In this episode, we focus on what happens between the scalp and the computer. EEG is not recorded as a “digital brainwave” right away. The raw electrical activity is incredibly small, easily contaminated by noise, and must be carefully amplified and converted into numbers before any software can analyze it. Understanding this path—from biological signal to digital data—is one of the most important foundations for anyone learning neuroscience or building BCIs.
From tiny voltages to usable data
The electrical changes EEG tries to measure are typically in the range of microvolts (millionths of a volt). For comparison, many everyday electrical signals you deal with in electronics are measured in volts. EEG is tiny. That’s why EEG hardware must be designed like a “magnifying glass” for voltage, but one that magnifies brain signals without magnifying noise even more.
To do that, a typical EEG recording system includes four main pieces:
Electrodes (the sensors on the scalp)
Amplifiers (to boost the tiny signal safely and cleanly)
Analog-to-Digital Conversion (ADC) (to convert the amplified signal into numbers)
Recording/streaming software (to store or transmit the digitized EEG)
Let’s walk through each part in the order the signal travels.
1) EEG hardware components
Electrodes and what they really measure
An electrode does not “capture thoughts.” It measures the voltage difference between two points. EEG always works by comparing one electrode to a reference (and often a ground), producing a signal like:
“How much higher/lower is the voltage at this scalp location compared to the reference location?”
This is why referencing matters: your measured EEG depends on what you compare against.
There are different electrode types (wet, saline, dry). Regardless of type, the goal is the same: create a stable electrical connection between scalp and hardware.
Amplifiers: why they are essential
EEG amplifiers do three critical jobs:
They amplify the microvolt-level EEG signal so it becomes large enough to digitize reliably.
They reject noise that appears similarly on both electrodes (more on that in CMRR).
They protect the participant by electrically isolating the person from dangerous currents.
EEG amplifiers are usually “differential amplifiers,” meaning they amplify the difference between an electrode and reference rather than absolute voltage.
2) Impedance and signal quality (why contact matters)
Impedance is like “resistance, but for AC signals.” In EEG, impedance mostly reflects how good the electrode-to-skin contact is.
Low impedance usually means good contact → cleaner signal.
High impedance often means poor contact → noisier signal, more artifacts, more sensitivity to movement.
Why does high impedance hurt?
 Because when contact is poor:
The signal becomes unstable and picks up more environmental noise (like 50/60 Hz powerline interference).
Small movements can cause big voltage changes.
The amplifier has to “work harder” and can end up amplifying unwanted noise.
Practical intuition:
 Think of impedance like a microphone connection. If the cable is loose, you don’t just get a quieter voice—you get crackling, hum, and random noise.
3) Common Mode Rejection Ratio (CMRR)
Your EEG electrodes don’t only “see” brain activity. They also pick up noise from the environment, especially:
Power lines
Electronics nearby
Cable movement
Muscle activity
A lot of that noise appears equally on both the electrode and the reference. This is called common-mode noise.
A good EEG amplifier tries to subtract common-mode noise out by amplifying only the difference between the two inputs. The measure of how well it does that is called:
CMRR (Common Mode Rejection Ratio)
CMRR describes how strongly the amplifier rejects signals that are common to both inputs.
Higher CMRR = better noise rejection
It’s one of the reasons EEG amplifiers are specialized and not the same as typical audio amplifiers.
Beginner-friendly example:
 If both electrodes pick up the same “buzz” from the room, a high-CMRR amplifier is good at canceling that buzz out so you mostly keep the real brain-related difference.
4) Analog-to-Digital Conversion (ADC)
Even after amplification, the EEG signal is still an analog voltage—continuously changing. Computers can’t store continuous voltages directly. They store numbers.
So we need an Analog-to-Digital Converter (ADC) to turn the smooth signal into a sequence of numbers.
An ADC does two key things:
A) Sampling (time discretization)
It measures the signal at regular time intervals.
 Example: 256 samples per second means the ADC records one value every 1/256 second.
B) Quantization (amplitude discretization)
It rounds the measured voltage to the nearest value allowed by its resolution.
 Example: a 16-bit ADC can represent 65,536 discrete amplitude levels.
So digitizing EEG means:
Turning time into “frames” (samples)
Turning voltage into “steps” (quantization levels)
5) ADC resolution (why “bits” matter)
ADC resolution is usually described in bits: 12-bit, 16-bit, 24-bit, etc.
More bits means:
More possible amplitude levels
Smaller steps between levels
Better ability to represent tiny differences


In EEG, higher resolution helps because brain signals are so small. But there’s a catch:
Higher resolution is only useful if noise is controlled
If your signal is already noisy due to bad electrode contact or movement, having extra bits won’t magically create cleaner EEG. It just measures the noise more precisely.
A helpful way to think:
Resolution controls how finely you can measure amplitude
Impedance + noise control determines whether that fine measurement is meaningful
6) Sampling theory: sampling rate, Nyquist, aliasing
Now we move to the most important “math idea” in this episode, but we can keep it intuitive.
Sampling rate
The sampling rate (or sampling frequency) is how many measurements you take per second.
128 Hz = 128 samples per second
256 Hz = 256 samples per second
512 Hz = 512 samples per second
Higher sampling rate means better ability to capture fast changes.
Nyquist theorem (the key rule)
The Nyquist theorem says:
To capture a frequency correctly, you must sample at at least twice that frequency.
So if you want to capture signals up to 40 Hz, you need at minimum:
80 Hz sampling rate (but in practice you choose higher for safety and filtering)
This “twice the highest frequency” limit is called the Nyquist frequency:
Nyquist frequency = sampling_rate / 2
Example:
Sampling rate = 256 Hz → Nyquist frequency = 128 Hz
 Meaning: you can represent frequencies up to 128 Hz in theory.
Aliasing (what happens when you sample too slowly)
If a signal contains frequencies higher than the Nyquist frequency, the ADC can’t represent them correctly. Instead, those high frequencies “fold” into the lower frequencies and show up as fake patterns.
That is aliasing:
 high-frequency content pretending to be a lower-frequency signal in the recorded data.
Beginner example:
It’s like filming a spinning wheel that appears to spin backward on camera. The wheel isn’t actually reversing—your sampling (frames per second) is too slow to capture the real motion.
In EEG, aliasing is dangerous because it can create misleading brainwave patterns that were never actually present.
How EEG systems prevent aliasing
EEG hardware uses anti-aliasing filters before the ADC. These filters remove frequencies above the Nyquist limit so they don’t fold into the recorded band.
Outcome: what you should understand after this episode
By the end of this episode, you should have a clear mental picture of how raw brain signals become digital EEG data:
EEG starts as tiny analog voltages on the scalp.
Electrodes need good contact; impedance strongly affects quality.
Differential amplifiers boost the signal while rejecting shared noise (CMRR).
The ADC converts the analog signal into numbers by sampling over time and quantizing amplitude.
ADC resolution affects how finely the signal is represented.
Sampling rate limits what frequencies can be recorded reliably (Nyquist).
Sampling too slowly causes aliasing, which can create fake low-frequency activity.


If you understand these concepts, you’ll be able to make better decisions later when working with real EEG: choosing sampling rates, understanding why noise appears, interpreting “bad data,” and designing BCI pipelines that start with solid measurements.

Day 5 – EEG Signals and Brain Rhythms
Objective: Identify and interpret EEG frequency components.
Topics Covered:
EEG rhythms


Delta


Theta


Alpha


Beta


Gamma


Relationship between rhythms and mental states


Time-domain vs frequency-domain representation


Power spectral density (conceptual understanding)


Outcome:
 Ability to associate EEG frequency bands with brain states and tasks.


Text:
EEG & BCI Learning Roadmap
So far in this roadmap we have been building the foundations needed to understand EEG and Brain–Computer Interfaces step by step.
In Episode 1, we explored the biological origin of EEG signals — how neurons communicate and how synchronized activity in the cortex can generate electrical patterns measurable from the scalp.
 In Episode 2, we looked at the historical development of EEG, from Hans Berger’s discovery of alpha waves to Jacques Vidal’s proposal of the first Brain–Computer Interfaces, and we connected EEG signals to brain anatomy and electrode placement.
 In Episode 3, we examined how EEG hardware works — how electrodes capture microvolt signals, how amplifiers strengthen them, and how analog brain signals are converted into digital data through sampling and analog-to-digital conversion.
Now that we understand where EEG signals come from and how they are recorded, the next step is learning how scientists interpret them. When we look at an EEG recording, we do not usually analyze the raw waveform alone. Instead, we study the rhythmic patterns contained within the signal, often called brain rhythms or EEG frequency bands.
Brain Rhythms: The Language of EEG
An EEG signal is not a single simple wave. Instead, it is a mixture of many oscillations occurring at different speeds. These oscillations are usually grouped into frequency ranges called EEG rhythms or frequency bands.
Frequency refers to how many cycles a wave completes per second and is measured in Hertz (Hz). Different frequency ranges correspond to different types of neural dynamics and are often associated with particular mental or physiological states. The most commonly studied EEG bands are delta, theta, alpha, beta, and gamma.
Although exact boundaries can vary slightly across studies, typical ranges are:
Delta: ~0.5–4 Hz


Theta: ~4–8 Hz


Alpha: ~8–12 Hz


Beta: ~12–30 Hz


Gamma: ~30 Hz and above


Each of these rhythms reflects patterns of synchronized neural activity across populations of neurons.
Delta Waves (δ)
Delta waves are the slowest and highest-amplitude EEG oscillations. They typically occur in the range of about 0.5 to 4 Hz.
Delta activity is most prominent during deep sleep, particularly during slow-wave sleep stages. These waves reflect highly synchronized neural activity across large regions of the cortex.
Although delta waves are usually associated with sleep, small amounts of delta activity can appear during wakefulness as well, especially in certain frontal brain regions or under conditions of fatigue.
In clinical neuroscience, abnormal delta activity during wakefulness can sometimes indicate neurological dysfunction, which is why delta rhythms are frequently analyzed in medical EEG.
Theta Waves (θ)
Theta waves occur roughly between 4 and 8 Hz.
They are commonly observed during:
Drowsiness


Early stages of sleep


Meditation or deeply relaxed states


Theta rhythms are also strongly linked to memory processes and cognitive workload. Research has shown that theta activity in the frontal cortex often increases during tasks that require working memory or mental effort.
Because of this relationship, theta activity is frequently studied in cognitive neuroscience and neuroergonomics.
Alpha Waves (α)
Alpha waves occur approximately between 8 and 12 Hz and are among the most recognizable EEG rhythms.
These waves are most prominent when a person is:
Awake


Relaxed


With eyes closed


Alpha activity is typically strongest in occipital regions at the back of the head. One of the earliest observations by Hans Berger was that alpha rhythms decrease when the eyes open or when a person begins focusing on a task. This phenomenon is known as alpha blocking or alpha desynchronization.
In many BCI systems, alpha rhythms — especially over sensorimotor areas — are used to detect imagined movement or changes in attention.
Beta Waves (β)
Beta waves typically occur between 12 and 30 Hz.
They are commonly associated with:
Active thinking


Focused attention


Problem solving


Cognitive processing


When the brain is actively engaged in a task or responding to external stimuli, beta activity tends to increase. In the sensorimotor cortex, beta rhythms are also important for motor control and are often studied in movement-related BCIs.

Gamma Waves (γ)
Gamma waves are the fastest commonly studied EEG rhythms, typically above 30 Hz.
These oscillations are believed to be involved in higher-level cognitive processes such as:
perception


attention


information integration


complex problem solving


Gamma activity is particularly interesting in neuroscience because it may reflect how different brain regions coordinate information during complex cognitive tasks.
However, gamma signals are often difficult to measure reliably in scalp EEG because they can be easily contaminated by muscle activity and other artifacts.
Brain Rhythms and Mental States
One important thing to understand is that brain rhythms do not occur in isolation. All frequency bands are present in the EEG signal at the same time. What changes is their relative strength, also called power.
For example:
During deep sleep → delta power increases


During relaxed wakefulness → alpha power becomes stronger


During active thinking → beta activity increases


Because of this, EEG analysis often focuses on how much power each frequency band contains, rather than simply whether the band exists.
Time-Domain vs Frequency-Domain Representation
When we record EEG, the signal initially appears as a waveform over time. This is called the time-domain representation.
In the time domain, we see how the voltage changes moment by moment. However, this view does not easily reveal which frequencies are present in the signal.
To analyze rhythms more clearly, researchers often transform the signal into the frequency domain. This is typically done using mathematical techniques such as the Fourier Transform.
In the frequency domain, instead of looking at voltage over time, we look at how much energy the signal contains at each frequency.
Power Spectral Density (PSD)
One of the most common ways to analyze EEG frequencies is through Power Spectral Density (PSD).
PSD describes how the power of a signal is distributed across different frequencies. In other words, it tells us which frequency bands contain the most energy.
For example, a PSD plot might show:
strong alpha power around 10 Hz when a subject is relaxed


increased theta power during mental effort


elevated beta activity during active cognitive tasks


PSD analysis is widely used in neuroscience research and in BCI systems because it allows researchers to extract meaningful features from EEG signals.
Why Brain Rhythms Matter for BCI
Understanding EEG rhythms is essential for building Brain–Computer Interfaces.
Many BCI systems rely on detecting changes in specific frequency bands. For example:
Motor imagery BCIs often detect changes in sensorimotor alpha and beta rhythms.


Attention monitoring systems may analyze theta and beta power.


Cognitive workload systems frequently examine frontal theta activity.


By identifying patterns in these frequency bands, algorithms can translate brain activity into commands or behavioral indicators.
Outcome of This Episode
By the end of this episode, you should understand:
What EEG frequency bands are


The typical ranges of delta, theta, alpha, beta, and gamma rhythms


How different rhythms relate to brain states and cognitive processes


The difference between time-domain and frequency-domain analysis


The basic idea behind power spectral density and why it is used in EEG analysis


With this knowledge, we are now ready to move further into EEG signal analysis and feature extraction — the techniques that transform brain signals into usable inputs for neuroscience research and real-world Brain–Computer Interfaces.

Day 6 – EEG Preprocessing and Artifact Removal
Objective: Learn how to clean EEG signals before analysis.
Topics Covered:
Preprocessing filters


Bandpass filtering


Notch filtering (power line noise)


Common EEG artifacts


Eye blinks (EOG)


Muscle activity (EMG)


Cardiac artifacts (ECG)


Independent Component Analysis (ICA) for artifact removal


Outcome:
 Understanding of why preprocessing is essential for reliable EEG analysis.

Day 7 – Epoching, ERP, and Spatial Filtering
Objective: Prepare EEG data for feature extraction and classification.
Topics Covered:
Epoching and trial segmentation


Baseline correction


Event-Related Potentials (ERP)


Spatial filtering concepts


Common Spatial Patterns (CSP)


Outcome:
 Ability to structure EEG data into meaningful trials and enhance class separability.

Day 8 – Feature Extraction and Classical Machine Learning
Objective: Convert EEG signals into machine learning features.
Topics Covered:
Feature extraction methods


Time-domain features


Frequency-domain features


Wavelet-based features


Spatial features


Dimensionality reduction


Principal Component Analysis (PCA)


Feature normalization


Classical machine learning models


Linear Discriminant Analysis (LDA)


Support Vector Machines (SVM)


Random Forest


Outcome:
 Understanding of complete classical EEG classification pipelines.

Day 9 – BCI Paradigms and Deep Learning
Objective: Learn modern EEG decoding approaches.
Topics Covered:
Brain–Computer Interface paradigms


P300


Steady-State Visual Evoked Potentials (SSVEP)


Motor Imagery


Deep learning models for EEG


EEGNet


Convolutional Neural Networks (CNN)


Long Short-Term Memory (LSTM)


Transformer-based models


Hybrid deep learning models


CNN + LSTM architectures


Outcome:
 Ability to select appropriate models for different EEG and BCI tasks.

Day 10 – Evaluation, Real-Time Systems, and Ethics
Objective: Understand deployment, evaluation, and ethical considerations.
Topics Covered:
Evaluation metrics


Accuracy


F1-score


Information Transfer Rate (ITR)


Cohen’s Kappa


Real-time BCI systems


Latency optimization


Online decoding


Transfer learning and GANs for EEG


Reducing calibration time


Data augmentation


Clinical EEG interpretation


Seizure detection


Slowing patterns


Coma-related EEG features


Ethics and neuroprivacy


Medical regulations


Ethical issues in BCI


Data privacy

