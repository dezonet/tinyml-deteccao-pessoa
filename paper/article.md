# The same answer on every board: a reproducible TinyML person-presence pipeline on RP2350, STM32L4 and ESP32-C6 microcontrollers

Osvaldo Janeri Filho, Norton Tessaroli Dezonet, Vinicius Antunes

## Abstract

We describe a small person-presence classifier that runs entirely on a microcontroller, together with a browser simulator that sends the same input bytes to the board and compares the two answers frame by frame. The network is a three-layer convolutional model with 3,585 parameters on 96×96 grayscale images. On a Raspberry Pi Pico 2 H (RP2350, 150 MHz) on an STM32 Nucleo-L476RG (80 MHz) and on an ESP32-C6 (160 MHz), the on-board output agreed with a reference build of the same C code on the class of all 40 test inputs, with a largest probability difference of 5×10⁻⁷. Median inference time was 65.3 ms, 368.8 ms and 1,034.5 ms respectively. A memory-reduced variant of the inference code, which produces the same output as the reference, lets the model run within 82 KB of RAM. We also report a negative result: trained only on synthetic scenes, the model raised false alarms on 99.2% of the empty frames of a real indoor dataset. Matching the simulator shows that the deployment is correct; it says nothing about whether the model is useful.

## 1. Introduction

Running inference on the device keeps images local and removes the dependence on a network. It also makes errors harder to see: a board that receives a frame and returns a number gives little indication of whether the number is right. This project was built for an embedded systems course with that problem in mind. We wanted (a) one model that runs on several boards, (b) a way to check each board against a reference using identical inputs, and (c) data that other students can reproduce and contribute to with their own hardware.

## 2. Model and training

The input is a 96×96 grayscale image scaled to [0, 1]. The network has three 3×3 convolutions with stride 2 and ReLU activation (8, 16 and 16 filters), global average pooling, and one dense unit with a sigmoid output. It has 3,585 parameters and needs about 1.16 million multiply-accumulate operations per frame. The output answers one question, whether a person is present. It does not localize people or detect protective equipment.

Training ran on a PC with TensorFlow/Keras, on 4,000 synthetic images (a corridor-like background, with or without a dark silhouette) with 800 images for validation, for 12 epochs. Validation accuracy was 97.5% for the floating-point model and 97.6% for an 8-bit integer (INT8) TensorFlow Lite version of 8.2 KB. All boards run the floating-point model; the INT8 file has not been executed on hardware.

An event is raised after three consecutive frames with probability of at least 0.5 and cleared by the first frame below it.

## 3. Implementation

### 3.1 Inference code

Inference is written in plain C without a machine learning runtime, with the weights compiled into the firmware. The same weights and operation order are reimplemented in JavaScript for the simulator. On 40 synthetic cases, both the JavaScript and the C implementations differed from Keras by at most 1.14×10⁻⁴ in probability and agreed on every class.

### 3.2 Fitting the model in less memory

The reference code keeps a floating-point copy of the input (36 KB) and two activation buffers (72 KB each). The STM32L476RG has 128 KB of RAM. The reduced variant keeps the input as 8-bit values, converting each to `value/255` when it is read, and lets the second and third convolutions write over their own input. With stride 2, and an output row no longer than an input row, a write never reaches a value that is still needed, provided each output pixel is computed completely before it is stored. One 72 KB buffer is then enough. On 60 frames (40 synthetic scenes and 20 frames of random noise), the reduced and reference versions produced identical outputs on the PC.

### 3.3 Protocol and firmware

The PC sends a frame of 9,216 bytes over USB serial and the board answers with one line of JSON containing the probability, the inference time measured on the board, the event state, and the sum of the received bytes, which the PC uses to reject corrupted frames. The Pico 2 firmware uses the Pico SDK. The Nucleo firmware is bare-metal, using the ST-Link virtual serial port and the cycle counter for timing. The ESP32-C6 firmware (Waveshare ESP32-C6-LCD-1.47) uses ESP-IDF and the chip's USB serial port, is written to draw the received frame and the result on the 1.47-inch display, and shares the reduced-memory inference code.

### 3.4 Simulator

The simulator plays a video in the browser, reduces each frame to 96×96, runs the JavaScript model, and, through the Web Serial API, sends the same bytes to a connected board. It logs every frame and event with the video time. It is published at <https://ojaneri.github.io/tinyml-deteccao-pessoa/>, where recorded board results can also be browsed.

## 4. Experiments

### 4.1 Board against reference

Forty synthetic inputs, converted to 8-bit values, were run on each board and on a PC build of the reference C code using the same bytes. The pass criterion, fixed before measuring, was the same class for all cases and a largest difference of at most 10⁻³.

| Board | Processor | Same class | Largest difference | Inference time (median) | RAM | Flash |
|---|---|---|---|---|---|---|
| Raspberry Pi Pico 2 H | RP2350, Cortex-M33, 150 MHz | 40 / 40 | 5×10⁻⁷ | 65.3 ms | 200 KB | 45 KB |
| STM32 Nucleo-L476RG | STM32L476RG, Cortex-M4F, 80 MHz | 40 / 40 | 5×10⁻⁷ | 368.8 ms | 82 KB | 32 KB |
| Waveshare ESP32-C6-LCD-1.47 | ESP32-C6, RISC-V RV32IMAC, 160 MHz | 40 / 40 | 5×10⁻⁷ | 1,034.5 ms | 98 KB | 211 KB |

The boards do not run identical code (the Pico uses the reference memory layout of Section 3.2, the other two the reduced one), and the flash and RAM figures come from different toolchains, so the table is not a comparison of the processors alone. The Nucleo takes 5.6 times longer while its clock is only 1.9 times slower. The reduced variant divides by 255 inside the convolution loop, which probably accounts for part of the gap, but we did not isolate its effect. The ESP32-C6 has the second highest clock and is the slowest by a wide margin. Its core has no floating-point unit, so every floating-point operation is done in software. This makes the quantized model the natural next experiment on this chip.

### 4.2 Sessions in the simulator

| Board | Frames compared | Same class as the browser | Largest difference | Videos |
|---|---|---|---|---|
| Pico 2 H | 210 | 210 | 1.0×10⁻⁶ | person crossing |
| Nucleo-L476RG | 29 | 29 | 1.0×10⁻⁶ | empty corridor, person crossing, person entering and leaving |

The browser analyses about ten frames per second and does not queue frames while the board is busy. In the Pico session 210 frames were skipped for this reason, one for each frame sent. The Nucleo, slower in both computation and serial transfer, saw only a small fraction of the frames, and its sessions were short. Probabilities are therefore compared frame by frame, but the board's event signal (the LED) can differ from the simulator's, because its three-frame filter sees a sparser sequence.

### 4.3 Full battery

A script then ran the same sequence on the three boards: protocol and edge cases (truncated frame, extra bytes before the header, all-black, all-white and random images, event filter), and every frame of four synthetic videos (360 frames). All three passed the seven protocol checks and matched the reference class on 360 of 360 frames, with a largest difference of 1×10⁻⁶. On these videos the model detected 99.1% of the frames with a person and raised false alarms on 0.7% of the others. The same videos, modified on the PC, show how fragile the model is: only 58.6% of the frames kept their class at half brightness or with Gaussian noise (standard deviation 10), and 41.4% with 60 grey levels added.

### 4.4 Real images

We evaluated the model on three test sequences from the PIROPO database (indoor room, perspective camera) [1], 765 frames in total: 501 with at least one annotated person and 264 empty. The model detected all occupied frames and also reported a person in 262 of the empty ones (99.2% false alarms), for an accuracy of 65.8%.

Retraining the same architecture on PIROPO training frames mixed with synthetic images did not fix this (63.4% accuracy, 97.7% false alarms).

As an exploratory step we changed the input to the absolute difference between the current frame and a picture of the empty room, and replaced average pooling by maximum pooling. Accuracy on the test sequences rose to between 86% and 91% across variants, with false alarms between 4% and 15%. These numbers are preliminary: each variant was trained once, the test sequences were used to compare variants, and the room and camera were the same as in training. The change has not been adopted in the simulator or the firmware.

## 5. Discussion

The parity results support a narrow claim: for these inputs, each board computes what the reference computes. This is worth checking before anything else, since it separates deployment errors from model errors. The real-image results show how large the second kind can be. A model that reaches 97.5% on synthetic validation data had essentially no ability to recognise an empty real room.

## 6. Limitations and future work

- The training data are synthetic, and the model is not usable on real cameras as it stands.
- The INT8 model has not run on a board, and no energy measurements were made.
- The parity test uses 40 synthetic inputs, and the Nucleo sessions are small.
- Next steps are training on real data with a held-out sequence for selection, deciding on the background-difference input, and running the INT8 model on the boards.

## 7. Reproducibility and privacy

Code, weights, firmware, board results and session logs are available under the MIT license at <https://github.com/ojaneri/tinyml-deteccao-pessoa>. A guide in the repository lets a coding assistant identify a connected board, build firmware, run the parity test and package the results. Frames are processed by the browser and the board; the published site does not upload them. The PIROPO videos are free for research use only and are not redistributed.

## References

[1] C. R. del Blanco, P. Carballeira, F. Jaureguizar, N. García, "Robust people indoor localization with omnidirectional cameras using a Grid of Spatial-Aware Classifiers", *Signal Processing: Image Communication*, vol. 93, 116135, 2021. <https://doi.org/10.1016/j.image.2021.116135>
