## 1
Uploads can be many gigabytes on poor networks, so send parts of a few megabytes and resume from the last one. The app servers only issue permission; bytes go straight to storage.

## 2
A workflow splits the file into few second segments and encodes each in resolutions from 240p to 1080p. Failed tasks retry alone, and the video publishes when the needed set is ready.

## 3
The manifest lists each quality and its segment addresses. If the last segment downloaded slowly, the player takes the next at a lower quality instead of stalling.

## 4
Segments never change, so they cache for a long time at the edge. The shield means a new popular video causes one origin fetch per segment, not one per edge location.

## 5
A newer codec might save 30% of bandwidth for several times the compute. On a video watched ten million times that pays off; on one watched twice it never does.

## 6
Twelve hundred segments on hundreds of workers finish together in minutes. Segments must start at key frames so that each decodes independently and switching works. A queue of segment jobs also lets capacity grow during an upload burst.

## 7
Encode a basic set at upload, then add better codecs once view counts justify it. Cold renditions can be deleted and recreated from the original. Most uploads are watched only a few times, so encoding everything in the costliest codec would waste money.
