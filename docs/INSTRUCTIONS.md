# Bird Feeder Camera Kit: Build Instructions

## Welcome

You are about to build a camera that watches your bird feeder through a window, works out which bird has landed, and sends a notification with a photo to your iPhone. All of the thinking happens on the little Raspberry Pi computer in this box. Nothing is sent to a company's servers except the notification itself.

The build takes an afternoon: about 30 minutes of assembly, 20 minutes of typing on your Mac, and some waiting while software installs. You will not write any code. Every command you need is printed here in a grey box, ready to copy.

Each step has a short **What this does** note. You can skip those and still finish, but they explain what is going on inside the box, which is the fun part.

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
| Raspberry Pi 4 computer | 1 | The brain. Runs the camera, both AI models and the web page. |
| microSD card, 16 GB or larger | 1 | The Pi's hard drive. You will put its software on this. |
| microSD card reader (USB-C) | 1 | Lets your Mac write to the card. Skip if your Mac has an SD slot. |
| Camera board (5MP OV5647) with small boards attached | 1 | The eye. The two small boards with dark bulbs are night lights; you won't use them through glass. |
| Lenses, labelled 60°, 20° and 10° | 3 | You use one, picked by how far away your feeder is (Step 3). The smaller the angle, the more it zooms in. |
| Short camera ribbon cable | 1 | Carries the picture from the camera to the Pi inside the case. It may already be plugged into the camera. |
| Case shell (top and walls) | 1 | 3D-printed. The camera mounts behind its front window; the vents keep the Pi cool. |
| Case base | 1 | The flat bottom plate. The Pi screws onto it. |
| Hood | 3 | One to match each lens. It screws onto the front around the lens, rests on the window and blocks reflections. |
| Mount plate (with two prongs) | 1 | Screws under the base and clips onto the suction-cup mount. |
| Suction-cup mount with thumbscrew | 1 | Holds the camera on the glass and lets you aim it. |
| Foam strip | 1 | Goes on the hood rim so it seals softly against the glass. |
| Small stick-on heatsink | 1 | Keeps the Pi's main chip cool in a sunny window. |
| Screws: 4 tiny (M2 × 6), 7 short (M2.5 × 6), 8 longer (M2.5 × 8) | 19 | Tiny: camera. Short: Pi and hood. Longer: closing the case and the mount plate. |
| Raspberry Pi power supply (USB-C) | 1 | Power. Use the official Pi supply; a phone charger can cause random restarts. |

**You also need:** your Mac, your iPhone, your Wi-Fi name and password, a small Phillips screwdriver, and an outlet near the window.

## Step 1: Install two apps

1. **On your Mac:** go to [raspberrypi.com/software](https://www.raspberrypi.com/software/), download **Raspberry Pi Imager** for macOS, open the download and drag Imager into your Applications folder.
2. **On your iPhone:** in the App Store, search for **ntfy** (by Philipp Heckel) and install it. It's free. Open it once and allow notifications when it asks. Don't subscribe to anything yet; you'll get your private topic name in Step 6.

**What this does:** Imager copies an operating system onto the SD card, the way an installer disk sets up a new computer. ntfy (say "notify") is a free messaging relay: the Pi sends a message to a private channel, called a *topic*, and every phone listening to that topic gets it as a notification.

## Step 2: Prepare the SD card

Put the microSD card in the card reader, plug it into your Mac, and open **Raspberry Pi Imager**. It walks you through a series of screens; the list on the left shows where you are.

1. **Device:** choose **Raspberry Pi 4**.
2. **OS:** choose **Raspberry Pi OS (other)**, then **Raspberry Pi OS Lite (64-bit)**. Lite means no desktop screen, which the camera doesn't need.
3. **Storage:** choose the SD card. Double-check it's the card (about 16 to 64 GB), not another drive. Everything on it will be erased.
4. **Customisation:** fill in each screen exactly as below. These settings let the Pi join your Wi-Fi by itself the first time it starts.
   - **Hostname:** `birdcam`
   - **Localisation:** time zone **America/New_York**, keyboard **us**
   - **User:** username `birder`, and a password you'll remember. Write it here: ____________________
   - **Wi-Fi:** your home Wi-Fi name and password, exactly as written, including capital letters
   - **Remote access:** turn on **SSH** and choose **Use password authentication**
   - **Raspberry Pi Connect:** leave off
5. **Write:** confirm. Your Mac may ask for its own password. Writing and checking takes about 5 minutes.
6. When Imager says it's finished, take the card out.

**What this does:** you just installed Linux, the operating system on most of the world's servers, and pre-set its name (`birdcam`), your login, and your Wi-Fi. SSH is a way to type commands on the Pi from your Mac over Wi-Fi, so the Pi never needs a screen or keyboard of its own.

## Step 3: Put the hardware together

Work on a table, with the power supply unplugged and set aside until Step 4. Everything goes into one case: the camera at the front, the Pi behind it.

**The camera**

1. **Remove the night lights.** Unscrew the two small boards with the dark bulbs from the camera board and set them aside. Their bulbs only bounce back off window glass.
2. **Swap the lens.** Hold the camera board face down, unscrew the small lens that came on it (counter-clockwise, all the way out), then screw in the lens for your feeder distance (table below) about halfway. Work quickly so dust can't settle inside, and don't touch either lens's glass. You'll focus it properly in Step 7.
3. **Check the ribbon cable.** If it isn't already plugged into the camera, gently pull the dark latch on the camera's connector out about 1 mm, slide the cable in with its **silver contacts facing the camera board**, and push the latch back in. It should not pull out with a light tug.
4. **Mount the camera in the shell.** Turn the shell upside down so you're looking inside. Slide the lens through the round hole in the front wall, with the ribbon connector at the **top** (nearest the shell's top plate). Fix the board to the two upright ribs with the **4 tiny screws**, snug but not tight (it's plastic).

**Which lens?** Measure roughly how far the feeder is from the window. Keep the other two lenses in the box in case you move the feeder.

| Feeder distance | Lens | Hood |
| --- | --- | --- |
| Under 5 feet | 60° | Shortest hood (60°) |
| About 10 feet | 20° | Middle hood (20°) |
| About 20 feet | 10° | Longest hood (10°) |

In between? Try the smaller angle first. If the whole feeder doesn't fit in the picture with some room around it, switch to the next wider one.

**The Pi**

5. **Add the heatsink.** Peel it and press it onto the large square chip in the middle of the Pi.
6. **Screw the Pi to the base** with **4 short screws**. It fits two ways round: turn it so the USB and network ports face the long empty end of the base. That end is the front, where the camera goes.
7. **Connect the camera to the Pi.** Find the long thin connector labelled **CAMERA**, between the micro-HDMI ports and the round audio jack. Gently lift its latch straight up. Slide the ribbon cable in with its **silver contacts facing the HDMI ports** (the blue strip faces the USB ports), then press the latch down.
8. **Insert the SD card** into the slot on the underside of the Pi, label side facing away from the board, until it stops.

**Close it up**

9. **Close the case.** Fold the shell over onto the base, letting the ribbon cable bend over the top of the Pi, and check that the power port lines up with the notch in the side. Turn the case over and fix it with **4 longer screws** from underneath, into the corners.
10. **Add the mount plate.** Screw it under the base with the other **4 longer screws**, prongs pointing away from the case.
11. **Add the matching hood (same angle as your lens).** Hold it against the front around the lens, turn it until its three holes line up with the holes in the case, and fix it with **3 short screws**. Peel the foam strip and stick it around the hood's rim.

**Don't plug in the power yet.**

**What this does:** the ribbon cable is 15 tiny wires side by side, carrying the picture as a fast digital signal. That's why it has to go in the right way round and fully seated. A lens's angle sets how much of the scene the camera sees. Each lens in the kit shows a strip about a metre wide at its feeder distance, so a small bird fills enough of the picture to identify. The hoods differ because a wide lens would see the inside of a long hood as dark corners. The heatsink and vents matter because the AI keeps the Pi's processor busy, and a computer that gets too hot slows itself down.

## Step 4: Start the Pi and install the bird camera software

Put the Pi near your Mac for now (anywhere in Wi-Fi range is fine). Plug in the power supply. A red light comes on and a green light flickers while it starts. **Wait 3 minutes**: the first start takes longer than usual.

**Connect from your Mac**

1. On your Mac, open **Terminal** (press Command-Space, type `Terminal`, press Return). A window with a text prompt appears. This is where you type commands for computers.
2. Copy this line, paste it into Terminal, and press Return:

```
ssh birder@birdcam.local
```

3. The first time, it asks *Are you sure you want to continue connecting?* Type `yes` and press Return.
4. Type the password you chose in Step 2 and press Return. **Nothing appears while you type a password; that's normal.**
5. The prompt changes to `birder@birdcam:~ $`. You are now typing on the Pi, not the Mac.

If it says *Could not resolve hostname*, wait two more minutes and try again. Still stuck? See Troubleshooting.

**Install**

6. Copy this line, paste it, and press Return:

```
curl -fsSL https://raw.githubusercontent.com/ryland-e-atkins/birdcam/main/install.sh | bash
```

7. Text will scroll past for **10 to 20 minutes** as it works through six steps. Leave the window open and let it run.
8. At the end it prints **All done!**, the web address of your camera, and your **ntfy topic name** (a long name starting with `birdcam-`). You'll find the topic on the Settings page later too, so you don't need to copy it now.
9. Type `exit` and press Return to disconnect. You can close Terminal.

If it says **No camera found**, unplug the power, re-seat both ends of the ribbon cable (Step 3), plug the power back in, wait 2 minutes, and run steps 1 to 6 again. Running the installer again is always safe.

**What this does:** `ssh` opened a remote command line on the Pi. The second command downloads the installer script with `curl` and runs it with `bash`. The installer adds the camera and AI software from Raspberry Pi's official package library, downloads the bird camera program and the two AI models (about 10 MB together), checks the models arrived undamaged, makes your private ntfy topic name, and sets the bird camera to start by itself whenever the Pi powers on. From now on you never need Terminal again unless you want to update.

## Step 5: Meet your bird camera

On your Mac or iPhone, connected to your home Wi-Fi, open Safari and go to:

```
http://birdcam.local
```

Add it to your bookmarks or your iPhone home screen. The page has three tabs.

- **Live** shows what the camera sees right now. **Whole view** is the full picture with an orange box marking the feeder box. **Feeder close-up** shows only what's inside the box, at full sharpness; you'll use it for focusing. The status line underneath tells you whether the camera is running, whether it's in daylight or night mode, whether something is moving, and the AI's current best guess with how sure it is.
- **Visitors** lists every bird visit with its photo, plus a table of this week's visitors. A wrong guess can be deleted.
- **Settings** has your ntfy topic name, a test button, and everything you can adjust (Step 8).

The page only works on your home Wi-Fi. That's on purpose: nobody outside your home can see your camera.

**What this does:** the Pi is running a small web server, the same kind of program that serves websites, but only to devices on your own network. `birdcam.local` is the name you gave the Pi in Step 2; your Mac and iPhone find it by asking the network, so you never need a numeric address.

## Step 6: Get notifications on your iPhone

1. On the bird camera page, open **Settings**. Your topic name is in the green box, something like `birdcam-k3x9...`. Copy it (on iPhone, tap and hold the box, then Copy).
2. Open the **ntfy** app and tap **+**.
3. Paste the topic name. Leave the server set to the default (ntfy.sh). Tap **Subscribe**.
4. Back on the Settings page, tap **Send a test notification**. Within a few seconds your phone should show *Bird camera test*.

Bird alerts look like **Northern Cardinal at your feeder**, with the photo and how sure the camera is. Tapping one opens the Visitors page (when you're on home Wi-Fi).

Treat the topic name like a password: anyone who knows it can see your alerts. If it ever gets out, tap **Make a new topic name** in Settings and subscribe to the new one instead.

**What this does:** the Pi sends each alert to the ntfy.sh relay, which pushes it through Apple's notification service to every phone subscribed to your topic. The relay keeps photos for only a few hours; the Visitors page keeps them on the Pi for 60 days.

## Step 7: Mount it at the window, aim and focus

**Pick the spot.** Use a window with a clear view of the feeder, up to about 20 feet away (with the matching lens), with no window screen in the way (a screen blurs everything). The camera does best when the sun isn't shining straight into it. Clean the glass where the hood will sit, inside and out if you can.

1. **Stick the suction cup** to the glass at the height of the feeder, pressing it flat and flipping its lever (if it has one).
2. **Attach the camera.** Slide the two prongs under the case between the mount's three prongs, push the thumbscrew through, and leave it loose.
3. **Plug in the power** and run the cable down to the outlet, leaving a little slack so it doesn't tug on the case. Wait 2 minutes.

If the window has a deep sill, you can stand the case on a GoPro-style tabletop stand instead of the suction cup. The prongs fit either.

**Aim**

4. Open **Live** on your phone, in **Whole view**. Tilt and turn the case until the feeder sits in the middle of the picture.
5. Let the foam on the hood rest lightly against the glass, then tighten the thumbscrew and the mount's joint. If the picture is upside down, change **Picture is upside down** in Settings.

**Focus.** This makes the biggest difference to how well birds are identified.

6. Switch to **Feeder close-up**.
7. Pull the case back from the glass a little, reach into the hood with two fingertips, and turn the lens a small amount, about a quarter turn. The picture lags about a second behind, so turn, then wait.
8. If it gets blurrier, turn the other way. Stop when the feeder's edges and perches look sharpest. If the lens has a thin locking ring, snug it against the lens to hold the focus.
9. Rest the hood back against the glass.

**Draw the feeder box**

10. Switch to **Whole view** and tap **Draw a new feeder box**. Drag a box around the feeder, with a little room around the perches where birds land.
11. Keep it snug. A box twice as big makes every bird look half the size to the AI, and swaying branches inside the box cause false alarms.

Then wait. Birds often take a day or two to get used to something new near their feeder.

**What this does:** the hood and foam block light from your room, so you don't get reflections of yourself and the lamp in every photo. Focus matters because the AI compares feather patterns: a blurry chickadee and a blurry titmouse look alike. The feeder box tells the camera where to pay attention. Only movement inside it wakes the AI, and only that part of the picture is examined, at full detail.

## Step 8: Fine-tune and everyday use

Give it a few days, then adjust on the **Settings** page and press **Save settings**. Changes take effect within seconds.

| If this happens | Change this |
| --- | --- |
| Lots of wrong names | Raise **at least __% sure** from 70 to 80 |
| Birds you can see never show up | Lower it to 60, then check focus and the feeder box |
| Too many notifications | Raise the **Wait __ minutes** cooldown, or turn on **Quiet hours** |
| Alerts from wind, shadows or squirrels | Set **Motion sensitivity** to low, or tighten the feeder box |
| Small birds missed | Set **Motion sensitivity** to high |
| You only want the log, not the buzzing | Untick **Send notifications** |

The camera keeps logging visits during quiet hours and cooldowns; it just doesn't buzz you.

**Turning it off.** Unplugging it works, but it's kindest to the SD card to shut down first: in Terminal, run `ssh birder@birdcam.local`, then `sudo poweroff`. Wait for the green light to stop flickering, then unplug.

**Updating.** If you're told a new version is available, connect as in Step 4 and run the same install command again. Your settings and photos are kept.

**What this does:** the confidence number is a trade-off every AI system makes. A high bar means fewer mistakes but more missed birds. A low bar catches more birds but guesses more often. There's no perfect setting, only the one you like best for your feeder.

## Troubleshooting

| Problem | Try this |
| --- | --- |
| `ssh` says *Could not resolve hostname* | Wait 2 more minutes. Check the Mac is on the same Wi-Fi. If it still fails, the Wi-Fi name or password in Step 2 probably had a typo: redo Step 2 with the card, then Step 4. |
| `ssh` says *Permission denied* | The password is wrong. Passwords are case-sensitive, and nothing shows on screen while you type. |
| Installer says **No camera found** | Unplug power, open the case (4 screws underneath), re-seat both ends of the ribbon cable (silver contacts toward the camera board, and toward the HDMI ports on the Pi), then run the installer again. |
| `http://birdcam.local` won't open | Use Safari on your home Wi-Fi. Unplug the Pi, plug it back in, wait 2 minutes. If you changed your Wi-Fi name or password, redo Steps 2 and 4. |
| Live page says **Camera not responding** | Unplug power, re-seat the ribbon cable at both ends, power back on. |
| Picture is black at night | Normal. The night lights are removed because they reflect off glass. Birds rarely visit at night anyway. |
| Daytime colours look pink or purple | The camera's day/night filter thinks it's dark. Ask your kit builder; the light sensor may need a small opening in the case. |
| Picture is blurry | Refocus (Step 7) and clean the glass. |
| Reflections or a glare spot | Make sure the foam ring touches the glass all the way round. Closing blinds behind the camera helps. |
| Test notification never arrives | Check the topic in ntfy matches Settings exactly. On the iPhone, check Settings, then Notifications, then ntfy is allowed. |
| Notifications come without the photo | In the ntfy app's settings, allow it to download attachments. |
| Pi restarts on its own | Use the official Raspberry Pi power supply. |

**Still stuck?** Connect as in Step 4, run the line below, and send a photo of the screen to your kit builder:

```
sudo journalctl -u birdcam -n 40 --no-pager
```
