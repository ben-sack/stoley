# After Hours roadmap

For Ben. Facts were read from [stoleymusic.com](https://stoleymusic.com) on 2026-12-22. The floor plan is in [floor-plan.md](floor-plan.md).

## Summary

The end state is one late-night listening bar that holds everything on Stoley's site. Each part of the site becomes an object you would find in that room. Everything is also in the simple view, so nobody needs 3D to find a track, a night or a booking contact.

| Zone | What it is for | Main action | Can we build it now? |
|---|---|---|---|
| Record cabinet | The 15 releases | Pick a sleeve, put the record on, press Play | Yes, with test loops until tracks arrive |
| CRT lounge | Video | Switch on, change channel | Yes, with a test pattern |
| Pool | A reason to stay | Aim, set power, shoot | Yes, needs nothing from Stoley |
| DJ booth | Live sets | Choose a set, open it on SoundCloud | Yes, as links |
| Artist story | Who Stoley is | Leaf through a zine | **No. There is no approved text or photo** |
| Poster wall | The two monthly nights | Open a poster | Yes, without dates |
| Bar | Booking and socials | Pick up a card | Links yes. The form needs a decision |

**Order.** Pool and TV move ahead of the content zones, so the room is worth exploring early. The shared room comes first because both need it.

| Step | Contains | Done when |
|---|---|---|
| v0.3, under way | Chair, record ritual, sound effects, fixes, hands if good enough | Ben approves the captures |
| v0.4 | Back room, pool, TV with test pattern, walking camera, zone menu | Pool and TV work by mouse, touch, keyboard and in the simple view |
| v0.5 | All 15 releases, booth links, posters, booking card | Every fact matches the live site or an answer from Stoley |
| v0.6 | Story, real audio and video | Stoley has supplied and approved them |
| v0.7 | Real phones, Safari, Firefox, slow networks, accessibility | Tested on devices, not emulated |
| v1.0 | Launch | The site source is reconciled, and Ben and Stoley approve |

**Two things block any merge to `main`.**

1. **This repo is older than the live site, and the newer source is missing.** Merging or deploying from here would remove two releases, the live sets, the video, the current nights and the working booking form. Find the newer source and move After Hours onto it.
2. **Booking is broken in this repo.** `components/Booking.tsx` says "Message Sent" and sends nothing, so an inquiry would be lost. The live site has already replaced this: it opens the visitor's email app with the message filled in, and says so.

**Most useful things to ask Stoley for, in order:** one track, the Twilight Zone video file, a short biography with three to five photos, and answers to the questions below.

## Questions for Stoley

| # | Question | Why |
|---|---|---|
| 1 | Is Annie on ClubView Records? | Ben says yes. The live site still says "Independent" |
| 2 | How should The View be described? | The live site calls it "ClubView's own cocktail lounge" with a monthly night. [theview.la](https://theview.la/) calls it a private, invitation-based event community hosted in private spaces. A public poster could send people to something they cannot enter |
| 3 | Which Würstküche hosts the monthly night? | The live site says "Los Angeles, CA". The SoundCloud set is titled "Wurstküche Venice" |
| 4 | Do the labels allow full tracks on this site? | Seeking Pleasure and Push That are on other people's labels. I have not seen any contract |
| 5 | Which address should bookings go to? | The live site publishes one. This repo shows `booking@stoley.com`, which the live site does not use. Do not use it until Stoley confirms it exists |
| 6 | May the press kit be the source for the biography? | The live site's code points to a PDF at `/epk/stoley-epk.pdf`, but the page does not link to it. I did not open it |

## Zones

### Record cabinet

- **Purpose:** hear and browse the music. It stays the centre of the room.
- **Content:** the 15 releases listed at the end. The ledge holds five now.
- **Main action:** choose a sleeve, watch the record go on, press Play. The arm moves only when sound really starts.
- **To reach 15:** keep five sleeves on the ledge and put the other ten in the open cabinet bays, to flip through like a crate. A ledge for 15 would be over 5 m long.
- **Simple view:** a list of 15 covers with title, year, label, a Play button when a track is approved, and the release's own link.
- **Needed from Ben or Stoley:**
  - audio for each release that should play here, as WAV or AIFF, with the title and written approval. Two Times / Pow Pow is an EP and needs a file per track
  - label permission for the two outside releases
  - larger covers, 1500 px or more. Today's are 640 px and go soft in close-up
  - the `twilight-zone` and `two-times-pow-pow` covers, which are on the live site and missing here

### CRT lounge

- **Purpose:** video, and a second place to sit.
- **Content:** the [Twilight Zone music video](https://www.youtube.com/watch?v=9YYlzaRv_uU), then live clips. An original test pattern until files arrive.
- **Main action:** power, channel and volume, on the set itself.
- **Limit:** a YouTube player cannot be drawn onto a 3D screen, because the browser does not give the page its picture. Until there is a file, the channel shows the test pattern and offers "Watch on YouTube".
- **Sound:** the TV and the record are one programme, so starting one pauses the other.
- **Simple view:** the video as an ordinary link or player, with a text title.
- **Needed:** the finished video file (MP4, 1080p or better) and approval to host it. For each live clip: the file, the event name, and confirmation that the venue, the camera person and any other artist agree. The Dropbox links in the live site's code were not opened.

### Pool

- **Purpose:** something to do while the music plays. It carries no information, so skipping it loses nothing.
- **Content:** a 7 ft table, 15 balls, a cue, a rack and a low lamp.
- **Main action:** aim, set power, shoot. Free play and "Rack again" first; rules later.
- **Simple view:** the same table drawn flat from above, with the same controls. If that costs too much, say "The pool table is only in the 3D room" rather than pretend.
- **Needed:** nothing from Stoley. Ben approves the look of the table.

### DJ booth

- **Purpose:** the long sets, kept apart from the releases.
- **Content:** three live sets, all on SoundCloud and all checked:
  - [Live at Lightning in a Bottle 2026](https://soundcloud.com/stoleyyyyy/stoley-live-lightning-in-a)
  - [Live at Brooklyn Navy Yard w/ FISHER](https://soundcloud.com/stoleyyyyy/stoley-live-brooklyn-navy-yard)
  - [Live at Würstküche Venice](https://soundcloud.com/stoleyyyyy/stoley-live-wurstkuche-venice-w-clubview-records)
  - plus [Friday Selects](https://open.spotify.com/playlist/2f9ab2rK1s4bDzGSfEU38c) on Spotify
- **Main action:** choose a set from a stack of labelled USB sticks or CDs. The room's music pauses and the set opens on SoundCloud in a new tab.
- **Later:** SoundCloud's own player in a panel, as the live site does. It plays its own sound, so it must first be connected to the pause rules.
- **Simple view:** the same links as a list.
- **Needed:** nothing for links. To play a set inside the room: the recording and clearance for every track in it, which is unlikely for a DJ set. I recommend staying with links.

### Artist story

- **Purpose:** who Stoley is, for a promoter or a new listener.
- **Content:** all that is published is one line: "DJ · Producer · Los Angeles, CA. House music built for the dance floor." That is not enough for a zone.
- **Main action:** open the zine on the lounge table and turn four to six pages.
- **Simple view:** the same words and photos as a normal page.
- **Needed, and it blocks the zone:** 150 to 300 words written or approved by Stoley, three to five photos with the photographer's name and permission, and a list of events that may be named. Until then the table holds a blank, closed book.

### Poster wall

- **Purpose:** where to see Stoley live.
- **Content:** the two monthly nights. **No dates are published**: the live site sends people to Instagram for them.
  - **Würstküche**, Los Angeles, monthly. Links to [@clubviewrecords](https://www.instagram.com/clubviewrecords/)
  - **The View**, West Los Angeles, monthly. Links to [theview.la](https://theview.la/). See question 2
- **Main action:** walk up, read, follow the link.
- **Simple view:** the same two entries as text.
- **Not to use:** the three past shows in this repo's `Shows.tsx`. The live site does not list them as shows.
- **Needed:** poster artwork from ClubView for each night. Without it the wall shows plain typeset cards, not invented posters. For dates: someone who will keep them current, or none at all. An old date is worse than no date.

### Bar

- **Purpose:** booking, contacts and socials.
- **Content:** a booking card and a matchbook. Links to [Instagram](https://www.instagram.com/stoleyyyyy/), [TikTok](https://tiktok.com/@stoleyyyyy), [Spotify](https://open.spotify.com/artist/3zhrErhSD05oqdDKVs8UVR), [SoundCloud](https://soundcloud.com/stoleyyyyy), [Beatport](https://www.beatport.com/artist/stoley/1074709), [YouTube](https://www.youtube.com/@ClubViewRecords), [ClubView Records](https://www.instagram.com/clubviewrecords/) and [Send promos](https://tstack.app/stoley).
- **Main action:** pick up the card and write.
- **Recommendation:** open the visitor's email app, as the live site does, and always show the address as text. A form that sends directly needs a mail service, spam protection and someone to watch it. If Ben wants that, it is a separate task.
- **Rule:** never say "sent" unless a server confirmed it.
- **Simple view:** the same form and links. It is also the fastest route on a phone.
- **Needed:** the booking address, confirmation of the "within 48 hours" promise, and the choice between email app and direct sending.

## Across all zones

- **Phones do not see the back room on arrival.** The phone view shows only the records (measured in the [floor plan](floor-plan.md)). Most social visitors are on phones, so v0.4 needs a visible menu of zones, not only objects to tap.
- **Every zone needs its own address,** such as `?view=pool`, so Stoley can link to it from Instagram. Three views work this way today.
- **Loading:** pool, TV, bar and booth load when someone heads for them. The first view is 10.7 MB of an allowed 12.

## Releases

Read from the live site's own data. The label column follows Ben where the two differ.

| # | Release | Year | Type | Label | Link | In this repo? |
|---|---|---|---|---|---|---|
| 1 | Twilight Zone | 2026 | Single | ClubView Records | [Spotify](https://open.spotify.com/track/4inrAwk18FsTHlnRdOZ44w) | **No** |
| 2 | Seeking Pleasure | 2025 | Single | Insomniac's In / Rotation | [Spotify](https://open.spotify.com/track/03eCZwVZ6nWfeXqDqiqwZF) | Label wrong |
| 3 | Annie | 2024 | Single | ClubView Records (Ben; live site says Independent) | [Spotify](https://open.spotify.com/track/1Sc2fUIyWVFJ8OCYytsdHu) | Label wrong |
| 4 | Push That | 2024 | Single | Fisher's Catch & Release | [Spotify](https://open.spotify.com/track/1xOYdelTPr55KdHr3iiojn) | Yes |
| 5 | Two Times / Pow Pow, w/ Hank K | 2023 | EP | ClubView Records | [SoundCloud](https://soundcloud.com/clubview-records/sets/hank-k-stoley-two-times-pow-pow-ep) | **No** |
| 6 | Brrr | 2023 | Single | Independent | [Spotify](https://open.spotify.com/track/2Rg7VlKADtSHzwI6pleOpG) | Yes |
| 7 | Kilimanjaro | 2023 | Single | Independent | [Spotify](https://open.spotify.com/track/4iZkI97FKipyhzJYGBhd7G) | Yes |
| 8 | Forget Her | 2023 | Single | Independent | [Spotify](https://open.spotify.com/track/1Xyw8fYljNs8uFCSQrH3E3) | Yes |
| 9 | Yesu | 2023 | Single | Independent | [Spotify](https://open.spotify.com/track/1EAP7GO8LDFeaZf8ZlQ1Ym) | Yes |
| 10 | Let It Whip | 2023 | Single | Independent | [Spotify](https://open.spotify.com/track/1Y4qvnKPHbiaR6z8p5wp5q) | Yes |
| 11 | Here We Go Again | 2023 | Single | Independent | [Spotify](https://open.spotify.com/track/7LG4NjxcFqOn7MVB1UB2f6) | Yes |
| 12 | Lies to be Told | 2022 | Single | Independent | [Spotify](https://open.spotify.com/track/3QcdSpI1VQ6lhWhllMFHY5) | Yes |
| 13 | Back to the Funk | 2022 | Single | Independent | [Spotify](https://open.spotify.com/track/0eHBcVWHOJkZjYP2dGc6bN) | Yes |
| 14 | Slave | 2022 | Single | Independent | [Spotify](https://open.spotify.com/track/2udKTrPokflrYVw7GDAZv3) | Yes |
| 15 | Shake That Thang! | 2022 | Single | Independent | [Spotify](https://open.spotify.com/track/5krI5TKu7yKG8t9C9d7uLU) | Yes |

This repo links every release to Stoley's artist page. The live site has a link per release, so After Hours should use those.

## How this was checked

- **Confirmed:** the release list, labels, nights and links are in the live page and its published code. SoundCloud and YouTube each returned the expected title for the three sets and the video. The video is on Stoley's own channel, `@stoleymusic`, while the site links `@ClubViewRecords`.
- **From the orchestrator's brief, not checked by me:** that the newer source is not on GitHub.
- **Assumptions:** that outside labels must approve full-track hosting, and that a DJ set cannot realistically be cleared. Stoley will know.
- **Not opened:** the individual Spotify links, the press kit and the Dropbox links.
