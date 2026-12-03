# Stella conversation workspace

From the home page select **Ask Stella anything**. The sidebar supports search by title, rename, archive, delete, bookmarks and local birth profiles. Settings → Remember conversations enables on-device persistence. Opening a thread restores its in-session draft. Tools → Read replies aloud uses an installed local browser voice matching the conversation language. Voice input records up to one minute, then submits the recording to local Faster Whisper. The transcript appears in the editable composer. The microphone button finishes capture and Stop discards it.

The chat backend accepts one JPEG, PNG or WebP of up to 2 MiB and 12 megapixels per turn. It strips metadata and resizes the image before local Qwen inference. For line overlays choose Palm reading and supply a tight upright palm crop. The client runs the upstream 512×512 segmentation model on demand. Its classes are heart (red), head (blue) and life (green). Results depend on crop and lighting. There is no hand tracking or verified interpretation. File preparation progress measures local file reading. Fetch streams model output.

Desktop and mobile captures and a transition recording are under output/chat. Chromium checks use synthetic data. Real-device keyboard and microphone permissions, sustained mobile performance and bilingual voices need further testing.
