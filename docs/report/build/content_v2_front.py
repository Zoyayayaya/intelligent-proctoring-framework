"""Front matter for the condensed edition: cover, certificate, declaration,
acknowledgements and abstract."""

from model import front

TITLE = "Intelligent Proctoring Detection Framework"
SUBTITLE = ("A Multimodal System for Behavioural Risk Assessment and "
            "Avatar-Based Feedback in Online Examinations")

front("cover",
      institution="[Institution Name]",
      department="[Department of Computer Science and Engineering]",
      title=TITLE,
      subtitle=SUBTITLE,
      degree="[Degree Programme]",
      author="Zoya [Surname]",
      roll="[Roll / Registration Number]",
      supervisor="[Supervisor Name]",
      year="2026",
      draft="Technical report  ·  December 2026")

front("page", title="Certificate",
      body=[
          "This is to certify that the project report entitled "
          f"\u201c{TITLE}\u201d, submitted by Zoya [Surname] "
          "([Roll / Registration Number]) in partial fulfilment of the "
          "requirements for the award of the degree of [Degree Programme], is a "
          "record of bona fide work carried out by the candidate under my "
          "supervision and guidance.",
          "The work has not been submitted elsewhere for the award of any other "
          "degree or diploma. The report has been checked for plagiarism and is "
          "found to be within the permitted limits.",
      ],
      signatures=[
          ("[Supervisor Name]", "Project Supervisor"),
          ("[Head of Department]", "Head of the Department"),
          ("[External Examiner]", "External Examiner"),
      ])

front("page", title="Declaration",
      body=[
          "I declare that this report is my own work and that all sources of "
          "information, code, data and prior research used in its preparation "
          "have been acknowledged. No part of this report has been copied from "
          "any other report or publication without attribution.",
          "The evaluation results reported in Chapter 5 were produced by the "
          "scripts described in this report and in the accompanying repository. "
          "Where a result could not be measured, it is reported as not measured "
          "rather than estimated.",
      ],
      signatures=[
          ("Zoya [Surname]", "Candidate"),
      ])

front("page", title="Acknowledgements",
      body=[
          "I would like to express my sincere gratitude to my project "
          "supervisor, [Supervisor Name], whose academic guidance, patient "
          "feedback and insistence on evidence shaped both this project and this "
          "report. The advice to separate what a system can demonstrate from "
          "what it can only suggest became a guiding principle of the work.",
          "I am grateful to the faculty and staff of [Department Name], "
          "[Institution Name], for providing the laboratory environment, "
          "equipment and academic resources that made the implementation and the "
          "measurements possible, and for the comments offered during the interim "
          "reviews. I also thank my peers and colleagues for the discussions that "
          "clarified several design decisions, and the participants of the "
          "informal usability checks for their time and their honest reactions to "
          "the virtual invigilator. No participant data appears in this report.",
          "Finally, I thank my family and well-wishers for their patience, "
          "encouragement and steady support throughout the project. Any "
          "shortcomings that remain are my own.",
      ])

front("abstract", title="Abstract",
      body=[
          "Online examinations remove the physical examination room but not the "
          "integrity problem the room was designed to manage. Manual invigilation "
          "does not scale, and many automated systems either monitor a single "
          "signal or produce one opaque verdict. This report presents the design, "
          "implementation and evaluation of the Intelligent Proctoring Detection "
          "Framework: a single-process, CPU-only application that combines face "
          "verification, iris-based gaze estimation, landmark-based head-pose "
          "estimation, phone detection, speech transcription and rule-based "
          "behavioural risk scoring, and presents the result through a "
          "three-dimensional virtual invigilator.",
          "Detector outputs are converted into duration-weighted event episodes, "
          "capped by evidence group, decayed over time and smoothed before "
          "display. The avatar is a presentation layer only: it maps the risk "
          "state to four server states and three facial expressions, selects a "
          "prioritised message with hysteresis and cooldowns, and never modifies "
          "the score. Every score point is traceable to a named contribution.",
          "Evaluation separates software conformance from detector accuracy. "
          "Deterministic harnesses confirm that the scoring and avatar rules "
          "behave as specified (11/11 and 13/13 checks), and the unit suite passes "
          "69/69. A synthetic landmark test produced no false gaze direction in "
          "7,500 neutral frames. The assembled system sustained about 30 captured "
          "and 13 analysed frames per second with a single feedback sample of "
          "2206.5 ms. On a preliminary single-participant corpus, gaze reached "
          "74.1 percent over the four measurable classes within the session that "
          "set the thresholds, head orientation remained at chance, and phone "
          "recall fell from 92 percent to 8 percent between a raised and a flat "
          "phone. These results are preliminary, and the report states their "
          "limits rather than generalising them.",
      ])
