# Demo and Safety Boundary

## Project boundary

NEBULA OS is a software-only demonstration prototype. All development and demonstrations run on a laptop. The project does not include or require physical helmet hardware, embedded firmware, hardware drivers, physical sensor integrations, or actuator connections.

## Input and data boundaries

- Helmet-related environmental and motion information may be simulated for demonstrations and testing. Label simulated input and output clearly wherever it is displayed, logged, or exported.
- YOLO26s and OpenCV may process laptop webcam input or prerecorded videos. Identify whether a demo uses live webcam footage or prerecorded content.
- Voice AI is a software-based module. Make microphone use and any recording clear to participants.
- Resource Manager may monitor actual laptop resources where supported by available software interfaces. If a measurement cannot be obtained, identify the result as fallback or unavailable; never invent hardware-specific measurements.
- Simulated vehicle detections must never be represented as real detections. Keep `real`, `simulated`, and `fallback` data modes distinct.

## Safety claims

This is a demonstration prototype, not a certified safety device. The prototype must not claim to prevent accidents or guarantee detection, warnings, or safety decisions. Treat model outputs as uncertain signals. Do not connect the software to actuators or safety-critical helmet controls.

Use consented, non-sensitive sample inputs and document demo assumptions, limitations, and fallback behavior. This guidance is not a claim of certification or real-world safety suitability.
