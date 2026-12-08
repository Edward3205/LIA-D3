# COLORSTATION

Team: EDWARD OLIVA, ZIMLA MOHAMED THASSIM,ABDEL ELLAH TALMSANI
Course: 420-302-VA Internet of Things, Fall 2026
Based on Quick Guide recipe: 2 AND Light follower
Board:  ESP32, OR RASPBERRY PI ONLY

## What it does
TWO OR THREE SENTENCES. WHAT IT READS, WHAT IT DECIDES, WHAT IT DOES, WHAT THE PAGE SHOWS.

## Wiring
THE PINS YOU USED, ONE PER LINE. A PHOTO: docs/wiring.png
Pin25:R in RGB LED, Pin26:G in RGB LED,B in RGB LED, Pin22: SDA, Pin21: SCL
## How to run it
    cd ~/iot/LIA-D3
    source .venv/bin/activate
    python main.py          (terminal A)
    python colorstation.py      (terminal B)
Then open http://THE-PI-ADDRESS:5001/

## What we changed
1. FIRST CHANGE: WHAT IT DOES, AND WHICH LINES OF main.py
	It is a new code and what it does is controls the color sensor and RGB LED.
2. SECOND CHANGE: WHAT IT DOES, AND WHICH LINES OF colorstation.py
	It displays it in the browser using the website link.

## Acceptance table
| ID | Test | Expected | Observed | OK |
|----|------|----------|----------|----|
| M1 | | | | |
| M2 | | | | |
| M3 | | | | |
| M4 | | | | |
| C1 | | | | |
| C2 | | | | |

## Limits and what we learned
ONE HONEST LIMIT OF THE SYSTEM. ONE THING EACH MEMBER LEARNED.
Edward: I learned that only one program can use the serial port at a time, so I had to stop the dashboard before I could copy files to the ESP32.
Zimla: The RGB LED can shine into the sensor and disturb its reading, so the two must be kept apart.
Abdel: I learned that an I2C scan (i2c.scan()) shows if a sensor is wired correctly: it found the TCS34725 at address 41 only after I swapped SDA and SCL in the code. 

