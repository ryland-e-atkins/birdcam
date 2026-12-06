# Bird Feeder Camera Kit: Build Instructions

## Welcome

This kit turns a Raspberry Pi 4 and a camera module into a bird feeder camera. It watches your feeder through a window, identifies birds with two small AI models running on the Pi itself, and sends a notification with a photo to your iPhone. It also serves a web page on your home network with a live view and a log of visitors.

Plan on an afternoon: half an hour of assembly, then setup from your Mac's Terminal and some waiting while software installs. There's no coding; every command is printed here, ready to paste.

Each section opens with a short note on what's going on behind the scenes, in case you want to dig further.

**How the camera decides it saw a bird.** It works in stages, and each stage only runs when the one before it finds something. This keeps a small computer fast enough to keep up.

1. **Something moved.** The Pi compares each new picture with the last few. If pixels inside the *feeder box* (an area you mark around the feeder) change, it wakes up the next stage.
2. **Is that a bird?** A small AI model trained on everyday photos looks for anything shaped like a bird and draws a box around it.
3. **Which bird?** A second AI model, trained by Google on hundreds of thousands of photos from the iNaturalist community, compares a close-up of that bird with about 965 species it knows.
4. **Is it sure?** One lucky guess is not enough. The same answer has to come up at least twice within a few seconds, and above a confidence level you can set.
5. **Tell you.** The visit is saved with its photo, and your phone gets a notification. The same kind of bird won't trigger another one for 15 minutes, so a cardinal that stays for lunch only buzzes you once.

If the camera names a bird that doesn't normally live in southern Ohio or northern Kentucky, it still tells you, but adds **unusual for this area, check the photo**. It is usually a wrong guess, but now and then it will be a real rarity.

## What's in the box

Lay everything out and check it off before you start.

| Part | Qty | What it does |
| --- | --- | --- |
| Raspberry Pi 4 (heatsink already fitted) | 1 | Runs the camera, both AI models and the web page. |
| microSD card, 16 GB or larger | 1 | The Pi's storage. You'll write its operating system in Step 2. |
| microSD card reader (USB-C) | 1 | Lets your Mac write the card. Skip it if your Mac has an SD slot. |
| Camera board (5MP OV5647) | 1 | The camera. Its lens unscrews, so you can fit the one that suits your feeder. |
| Lenses, labelled 60°, 20° and 10° | 3 | You'll use one, picked by how far away the feeder is (Step 3). |
| Short camera ribbon cable | 1 | Connects the camera to the Pi. It may already be plugged into the camera. |
| Case shell (top and walls) | 1 | 3D-printed. The camera mounts behind its front wall; the vents keep the Pi cool. |
| Case base | 1 | The Pi screws onto it. The engraved arrow marks the front. |
| Hoods, labelled to match the lenses | 3 | Screws on around the lens to keep room reflections off the window. |
| Mount plate (two prongs) | 1 | Screws under the base. The stand, or any GoPro-style mount, clips onto it. |
| Tilt stand (three legs) | 1 | Sits on the windowsill. Its hinge sets the camera's up/down angle. |
| Thumbscrew and nut | 1 each | The hinge pin between the mount plate and the stand. |
| Screws: 4 tiny (M2 × 6), 7 short (M2.5 × 6), 8 longer (M2.5 × 8) | 19 | Tiny: camera. Short: Pi and hood. Longer: closing the case and fixing the mount plate. |
| Raspberry Pi power supply (USB-C) | 1 | Use the official supply; a phone charger can cause random restarts. |

**You also need:** your Mac, your iPhone, your Wi-Fi name and password, a small Phillips screwdriver, and an outlet near the window.

## Step 1: Install two apps

The Pi runs headless, with no screen or keyboard, so you'll set it up from your Mac. Two free apps cover everything: Raspberry Pi Imager writes the operating system to the SD card, and ntfy delivers the bird alerts to your phone. ntfy is a simple publish/subscribe relay: the Pi publishes to a private *topic*, and any phone subscribed to that topic gets the notification.

1. **On your Mac:** go to [raspberrypi.com/software](https://www.raspberrypi.com/software/), download **Raspberry Pi Imager** for macOS, open the download and drag Imager into your Applications folder.
2. **On your iPhone:** in the App Store, search for **ntfy** (by Philipp Heckel) and install it. Open it once and allow notifications when it asks. Don't subscribe to anything yet; your private topic name comes in Step 6.

With both apps installed, you're ready to set up the SD card.

## Step 2: Prepare the SD card

Imager writes Raspberry Pi OS Lite (64-bit, no desktop) to the card. It also lets you preset the hostname, your login, your Wi-Fi and SSH access, so the Pi joins your network by itself on first boot and you can log in to it from your Mac.

Put the microSD card in the reader, plug it into your Mac, and open **Raspberry Pi Imager**. It walks you through a series of screens; the list on the left shows where you are.

1. **Device:** choose **Raspberry Pi 4**.
2. **OS:** choose **Raspberry Pi OS (other)**, then **Raspberry Pi OS Lite (64-bit)**.
3. **Storage:** choose the SD card. Double-check it's the card (about 16 to 64 GB), not another drive; everything on it will be erased.
4. **Customisation:** fill in each screen exactly as below.
   - **Hostname:** `birdcam`
   - **Localisation:** time zone **America/New_York**, keyboard **us**
   - **User:** username `birder`, and a password you'll remember. Write it here: ____________________
   - **Wi-Fi:** your home Wi-Fi name and password, exactly as written, including capital letters
   - **Remote access:** turn on **SSH** and choose **Use password authentication**
   - **Raspberry Pi Connect:** leave off
5. **Write:** confirm. Your Mac may ask for its own password. Writing and verifying takes about 5 minutes.
6. When Imager says it's finished, take the card out.

Keep the card handy: it goes into the Pi while you assemble the case.

## Step 3: Assemble the case

Everything lives in one printed case: the camera behind the front wall and the Pi behind it, joined by the short ribbon cable to the Pi's CSI camera connector. That cable carries the image as a fast digital signal, so it only works fully seated and the right way round. The case clips onto the tilt stand with a GoPro-style hinge that sets the up/down angle.

**Choose the lens.** The lens sets how much of the scene the camera sees. Each one in the kit shows a strip about a metre wide at its feeder distance, which keeps small birds big enough in the picture to identify. Measure roughly how far the feeder is from the window:

| Feeder distance | Lens | Hood |
| --- | --- | --- |
| Under 5 feet | 60° | Shortest (60°) |
| About 10 feet | 20° | Middle (20°) |
| About 20 feet | 10° | Longest (10°) |

In between? Try the smaller angle first; if the whole feeder doesn't fit in the picture with some room around it, go one wider. Keep the spare lenses and hoods in case the feeder moves.

**The camera**

1. **Fit your lens, if needed.** Each lens is labelled with its angle. If the one on the camera is the one you picked, skip to the next step. Otherwise, hold the camera board by its edges with the lens pointing up, unscrew the lens counter-clockwise until it comes out, and screw your choice in about halfway. Be quick to keep dust off the sensor, and don't touch the glass. You'll focus it in Step 7.
2. **Check the ribbon cable.** If it isn't already plugged into the camera, gently pull the dark latch on the camera's connector out about 1 mm, slide the cable in with its **silver contacts facing the camera board**, and push the latch back in. It shouldn't pull out with a light tug.
3. **Mount the camera in the shell.** Turn the shell upside down so you're looking inside. Slide the lens through the round hole in the front wall, with the ribbon connector at the **top** (nearest the shell's top plate). Fix the board to the two upright ribs with the **4 tiny screws**, snug but not tight. Mounted this way the camera sees the world upside down; the software flips the picture back by default.

**The Pi**

4. **Screw the Pi to the base.** The four screw holes form a rectangle, so the Pi fits two ways round, but only one is right: turn it so the USB and network ports face the **arrow engraved on the base**. Fix it with **4 short screws**.
5. **Connect the camera to the Pi.** Find the long thin connector labelled **CAMERA**, between the micro-HDMI ports and the round audio jack. Lift its latch straight up, slide the ribbon cable in with its **silver contacts facing the HDMI ports**, then press the latch down.
6. **Insert the SD card** into the slot on the underside of the Pi, label facing away from the board, until it stops.

**Close it up**

7. **Close the case.** Fold the shell over onto the base, letting the ribbon cable bend over the top of the Pi. The power port should line up with the notch in the side and the SD card with the notch at the back. Turn the case over and fix it with **4 longer screws** into the corners.
8. **Fix the mount plate** under the base with the other **4 longer screws**, prongs pointing away from the case.
9. **Clip it onto the stand.** Drop the nut into the hexagonal pocket on the side of the stand's hinge. Slide the mount plate's two prongs between the stand's three, push the thumbscrew through from the other side and thread it into the nut. Leave it loose so you can aim later.

Set the hood aside for now. It covers the lens, so it goes on after you've focused in Step 7. With the case together, you're ready to power it up.

## Step 4: Power up and install the software

On first boot the Pi joins your Wi-Fi and starts an SSH server, so you can log in from your Mac's Terminal. One install command then pulls the bird camera software from GitHub, adds the camera and AI libraries from Raspberry Pi's package repository, downloads the two AI models (about 10 MB, checked against known checksums), creates your private ntfy topic, and sets everything up as a service that starts on every boot.

Set the camera next to your Mac for now (anywhere in Wi-Fi range works) and plug in the power supply. A red light comes on and a green one flickers. **Wait 3 minutes**; the first boot takes longer than usual.

**Connect from your Mac**

1. Open **Terminal** (Command-Space, type `Terminal`, press Return).
2. Paste this and press Return:

```
ssh birder@birdcam.local
```

3. The first time, it asks *Are you sure you want to continue connecting?* Type `yes` and press Return.
4. Type the password you chose in Step 2 and press Return. Nothing shows while you type a password; that's normal.
5. The prompt changes to `birder@birdcam:~ $`. You're now working on the Pi.

If it says *Could not resolve hostname*, wait two more minutes and try again, or see Troubleshooting.

**Install**

6. Paste this and press Return:

```
curl -fsSL https://raw.githubusercontent.com/ryland-e-atkins/birdcam/main/install.sh | bash
```

7. It works through six stages over **10 to 20 minutes**. Leave the window open.
8. At the end it prints **All done!**, the camera's web address, and your **ntfy topic name** (starting with `birdcam-`). The topic also appears on the Settings page, so you don't need to copy it now.
9. Type `exit` and press Return to log out.

If it says **No camera found**, unplug the power, open the case (4 screws underneath), re-seat both ends of the ribbon cable, close it up, plug the power back in, wait 2 minutes, and repeat from step 1. Running the installer again is always safe.

The camera is now running. Next, check on it from your browser.

## Step 5: Meet your bird camera

The Pi serves a small web page that only devices on your home network can reach. `birdcam.local` is the hostname you set in Step 2; Macs and iPhones resolve `.local` names by themselves (it's called mDNS), so you never need an IP address.

On your Mac or iPhone, on your home Wi-Fi, open Safari and go to:

```
http://birdcam.local
```

Bookmark it, or add it to your iPhone home screen. The page has three tabs:

- **Live** shows the camera feed. **Whole view** is the full picture, with an orange box marking the *feeder box*: the area the camera watches for birds. **Feeder close-up** shows just that area at full resolution, which you'll use for focusing. The status line underneath shows whether the camera is running, day or night mode, whether anything is moving, and the AI's current best guess with its confidence.
- **Visitors** is the photo log of every bird visit, plus a summary of this week's visitors. You can delete wrong guesses.
- **Settings** has your ntfy topic, a test button, picture rotation, light or dark appearance, and the detection settings covered in Step 8.

Keep the page open; the Settings tab is where you'll set up notifications next.

## Step 6: Get notifications on your iPhone

Each sighting goes to the ntfy.sh relay, which pushes it to your phone through Apple's notification service. The relay keeps photos for a few hours; the Pi keeps its own copies for 60 days. Anyone who knows your topic name can read your alerts, so treat it like a password.

1. On the **Settings** page, copy the topic name from the green box (on iPhone, tap and hold it, then Copy).
2. Open the **ntfy** app and tap **+**.
3. Paste the topic name, leave the server on the default (ntfy.sh), and tap **Subscribe**.
4. Back on the Settings page, tap **Send a test notification**. Within a few seconds your phone should show *Bird camera test*.

Bird alerts look like **Northern Cardinal at your feeder**, with the photo and the camera's confidence. Tapping one opens the Visitors page when you're on home Wi-Fi. If the topic name ever gets out, tap **Make a new topic name** and subscribe to the new one.

With alerts working, the last step is setting the camera up at the window.

## Step 7: Set it up at the window

Three things decide how well birds get identified: the aim, the focus, and the feeder box. The AI tells similar species apart by feather pattern, so focus matters most: a soft chickadee and a soft titmouse look alike. The hood keeps reflections of the room off the glass, but it covers the lens, so you'll focus first and fit the hood last.

**Pick the spot.** Choose a window with a clear view of the feeder and no screen in the way (a screen blurs everything). The camera does best when the sun isn't shining straight into it. Clean the glass in front of the camera.

1. **Place the stand** on the sill close to the glass, with its two front feet toward the window. Run the power cable to the outlet with a little slack, plug it in and wait 2 minutes.

**Aim**

2. Open **Live** on your phone in **Whole view**. Turn the stand until the feeder is centred left to right, then tilt the case on its hinge until the feeder is centred top to bottom. Tighten the thumbscrew.
3. If the picture is sideways or upside down, change **Rotate the picture** in Settings. This also lets you mount the case on its side if that suits your window better.

**Focus**

4. Switch to **Feeder close-up**.
5. Turn the lens about a quarter turn at a time. The picture lags about a second behind, so turn, then wait.
6. If it gets blurrier, go the other way. Stop when the feeder's edges and perches look sharpest. If the lens has a thin locking ring, snug it against the lens to hold the focus.

**Fit the hood**

7. Screw the hood that matches your lens onto the front with **3 short screws**, turning it until its holes line up.
8. Slide the stand forward until the hood's rim is just short of the glass. A gap of a few millimetres is fine.

**Draw the feeder box**

9. Switch to **Whole view** and tap **Draw a new feeder box**. Drag a box around the feeder, with a little room around the perches where birds land.
10. Keep it snug. The camera only reacts to movement inside the box and examines just that area at full detail, so a box twice as big makes every bird look half the size to the AI, and swaying branches inside it cause false alarms.

Birds often take a day or two to get used to something new near their feeder. Once they're visiting, use the settings below to fine-tune.

## Step 8: Fine-tune and everyday use

Most adjustments live on the Settings page and take effect within seconds of pressing **Save settings**. The main one is the confidence level, the usual trade-off with any classifier: a higher bar means fewer wrong names but more missed birds, a lower bar the reverse. Give it a few days before changing anything.

| If this happens | Change this |
| --- | --- |
| Lots of wrong names | Raise **at least __% sure** from 70 to 80 |
| Birds you can see never show up | Lower it to 60, then check focus and the feeder box |
| Too many notifications | Raise the **Wait __ minutes** cooldown, or turn on **Quiet hours** |
| Alerts from wind, shadows or squirrels | Set **Motion sensitivity** to low, or tighten the feeder box |
| Small birds missed | Set **Motion sensitivity** to high |
| Picture sideways or upside down | Change **Rotate the picture**, then redraw the feeder box |
| Page too bright in the evening | Set **Appearance** to Dark, or Match my device |
| You only want the log, not the buzzing | Untick **Send notifications** |

Visits are still logged during quiet hours and cooldowns; they just don't buzz your phone.

**Turning it off.** Unplugging works, but shutting down first is kinder to the SD card: run `ssh birder@birdcam.local`, then `sudo poweroff`, and unplug once the green light stops flickering.

**Updating.** When a new version is out, connect as in Step 4 and run the same install command again. Your settings and photos are kept.

## Optional upgrades

None of these are needed, but they can help depending on your window.

- **GoPro-compatible suction-cup mount.** Holds the camera on the glass instead of the sill, which helps with a narrow or low sill, or a feeder well above the window. It clips onto the same mount plate as the stand, and it lets the hood sit right against the glass.
- **Foam weatherstrip on the hood rim.** A ring of thin self-adhesive foam lets the hood rest directly on the glass and seals out the last of the room's reflections. Most useful with the suction-cup mount.
- **Other M12 lenses.** Any M12 lens screws into the camera. If you move the feeder somewhere the three kit lenses don't suit, a narrower lens reaches farther and a wider one fits a closer feeder.

## Troubleshooting

| Problem | Try this |
| --- | --- |
| `ssh` says *Could not resolve hostname* | Wait 2 more minutes and check the Mac is on the same Wi-Fi. If it still fails, the Wi-Fi name or password in Step 2 probably had a typo: redo Step 2, then Step 4. |
| `ssh` says *Permission denied* | Wrong password. Passwords are case-sensitive, and nothing shows on screen while you type. |
| Installer says **No camera found** | Unplug the power, open the case (4 screws underneath) and re-seat both ends of the ribbon cable: silver contacts toward the camera board at one end, toward the HDMI ports at the other. Then run the installer again. |
| `http://birdcam.local` won't open | Use Safari on your home Wi-Fi. Unplug the Pi, plug it back in and wait 2 minutes. If you've changed your Wi-Fi name or password, redo Steps 2 and 4. |
| Live page says **Camera not responding** | Unplug the power, re-seat the ribbon cable at both ends, and power back on. |
| Picture is sideways or upside down | Change **Rotate the picture** in Settings, then redraw the feeder box. |
| Picture is black or grey at night | Normal: the camera has no night lights, and birds rarely visit after dark. |
| Daytime colours look pink or purple | The camera's day/night filter thinks it's dark. Ask your kit builder; the light sensor may need an opening in the case. |
| Picture is blurry | Take the hood off, refocus (Step 7), and clean the glass. |
| Reflections or a glare spot | Move the stand so the hood rim is just short of the glass. Closing blinds behind the camera helps. |
| Test notification never arrives | Check the topic in ntfy matches Settings exactly, and that notifications are allowed for ntfy in the iPhone's Settings. |
| Notifications come without the photo | In the ntfy app's settings, allow attachments to download. |
| Pi restarts on its own | Use the official Raspberry Pi power supply. |

**Still stuck?** Connect as in Step 4, run the line below, and send a photo of the screen to your kit builder:

```
sudo journalctl -u birdcam -n 40 --no-pager
```
