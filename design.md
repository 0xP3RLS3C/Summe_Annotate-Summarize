# Lecture notes — app design

This file is the living design for the lecture-notes app. Use this chat to design screens, flows, copy, and product shape. Building starts only when you ask to implement.

## How to use this chat

- Drop a design goal, a screen problem, a flow, a visual note, or a constraint.
- Design is captured here first. Implementation stays in a separate step.
- Project priorities and to-dos stay in `backlog.md`.

## Product today

A Hebrew, right-to-left Streamlit page for students. The first screen is a project list. Each project holds its own lecture notes. Inside a project, every lecture action still goes through Summe:

1. Open or create a project.
2. Tap Summe, then record a live lecture, upload audio/video, or paste a transcript.
3. Transcribe in the browser with tinyasr.
4. After a transcript exists, add course name and key terms.
5. Clean the transcript, then summarize it in two model passes.
6. Read the summary, open the cleaned text as a secondary view, then download PDF, clean text, Markdown, or the raw transcript.

Core bet: after an editor pass that keeps the lecturer’s content, a student would trust the structured summary.

## Project home

Status: implemented.

The first screen after the optional password is a project list, not the lecture recorder. Summe is the logo. Each project is a notebook for one course or topic.

- Create a project with a name.
- Open a project from the list.
- חזרה לפרויקטים returns to the list.
- Inside an open project, on the idle or menu screen, שנו שם lets the user change the project name. The new name is saved in `library/<project-id>/project.json`. An empty name is rejected. The project id stays the same, and the lectures stay in that project. The project list then shows the new name.
- Inside an open project, on the idle or menu screen, מחקו פרויקט asks for confirmation, then deletes the project and its lectures from disk. Delete is blocked while a lecture in that project is still running.
- Inside a project, saved lectures appear as a list. Each lecture has שנו שם. The new lecture name is saved on the lecture record and shown in the list. An empty name is rejected. Opening one shows its summary and downloads when those exist, or the course-and-terms step when only a transcript was saved.
- Projects and lectures stay on disk under `library/`, so a refresh does not wipe them.

## Main page — first design

Status: implemented.

Inside a project the page is clean, minimal, and modern. The lecture control is Summe, an avatar button. Every lecture action goes through Summe.

### Idle

- Warm, quiet page. No sidebar, no transcript box, no sample button, no model picker.
- Center: a circular Summe avatar that is itself the button.
- Under the avatar: the name Summe, then one line — לחצו כדי להתחיל.
- Optional app password still gates the page before the project home.
- Saved lectures for the open project sit with Summe on this idle screen.

### Through Summe

Tap Summe. Three actions appear, still attached to Summe:

- הקליטו — start live recording
- העלו הקלטה — upload audio or video
- הדביקו תמלול — paste a transcript

Course name and key terms stay off the idle page. After a transcript exists, Summe asks for them in one short step before cleanup.

### Recording

- The page stays empty except Summe and a short live caption.
- Summe shows that she is listening. Tap Summe again to stop.
- Live transcript is a quiet line under Summe, not a large text area.

### After stop, upload, or paste

- Summe cleans, then summarizes. Status sits under the avatar: מנקה ומסכמת.
- The summary then becomes the page. Cleaned text is available as a secondary view.
- Download stays a quiet action after the summary.
- Summe remains the way to start the next lecture.

### Hidden from the main page

- Gemini key, model choice, sample transcript, and auto-summarize live off this screen.
- Deployed use keeps the Gemini key on the server.

## Design constraints already in the product

- Hebrew UI, RTL layout
- tinyasr runs in the browser; the host does not need the large speech files
- Cleanup and summary are separate model calls
- Gemini key should stay off the student-facing page when deployed
- First real course: אמלט, Latin America / populism lecture

## Next visual pass — implemented

- One template for the whole page: avatar, action buttons, text boxes, course fields, summary, and downloads share the same warm paper, cream fields, terracotta actions, and local Hebrew-capable serif stack.
- The page uses FrankRuehl with David, Gisha, and Segoe UI as local fallbacks. Hebrew stays readable. No remote font is loaded.
- Summe is a cute mixed figure: alien antennae, large eyes, a small human smile, and animal ears with whiskers. The figure is the logo and remains the main button. The name stays Summe.
- On the paste / תמלול step, חזרה לתפריט returns to the three actions: הקליטו, העלו הקלטה, הדביקו תמלול. The same back control is on the course-and-terms step. Tapping Summe on those steps also returns to the menu.
- Summe sits slightly lower inside the circular badge so the ears and antennae have room above them. The circle itself stays in place. The figure was later raised a little inside the circle.
- A third note was started and not finished yet.
- If the server has no Gemini key, a local key field appears after Summe is tapped. After a key is checked and accepted, the field hides. A rejected key keeps the field and shows the error. A server `GEMINI_API_KEY` keeps the field hidden.

## Open design questions

- The Summe flow asks for the course after the transcript exists. The course name can still be left empty, and the download title then becomes הרצאה.
- Leftover transcription errors still appear in cleaned text and the summary.
- Mobile use is listed later in the backlog and has no design yet.
- If the server has no Gemini key, a quiet local key field appears after Summe is tapped until that key is accepted. Deployed use keeps the key on the server.
- A third visual note was started and not finished.

## Decisions

- This chat designs the app. It does not change product priorities in `backlog.md`.
- Do not implement a design until asked.
- The main page is clean, minimal, and modern.
- Every lecture action goes through the Summe avatar button.
- The first Summe main-page design is implemented.
- Next visual pass is implemented: one shared style for every control including text boxes; FrankRuehl and local Hebrew fallbacks. Summe is now a cute mixed alien-human-animal figure, and paste / תמלול has a back path to the menu. A third visual note remains unfinished.
- The first screen is a project list. Each project keeps its own lectures on disk. Implemented.
- A project can be renamed from inside the open project. The name is stored in `project.json`. The project id and its lectures stay the same. Implemented.
- A lecture can be renamed from the project lecture list. The lecture name is stored on the lecture record. Implemented.
- A project can be deleted from inside the open project after confirmation. The project folder and its lectures are removed from disk. Implemented.
