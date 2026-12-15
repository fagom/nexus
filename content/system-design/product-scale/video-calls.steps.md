## 1
A recording or broadcast can buffer for seconds; a conversation cannot. That one requirement shapes every other choice. Measure delay, packet loss and jitter from the client, not only server health.

## 2
With full mesh each uploads nine streams at about 1 Mbit/s, 9 Mbit/s up, and encodes each. It works for two or three people only. Phones also run out of battery and processor well before that.

## 3
A selective forwarding unit receives one stream per sender and copies it to others. It avoids decoding, so one server handles many meetings. It costs bandwidth on the server, which is the main bill.

## 4
A sender encodes perhaps three resolutions. The person shown large gets the high one, thumbnails get the low one, and hidden tiles get nothing. The receiver reports its bandwidth, and the server switches layers to match.

## 5
Retransmitting a late packet is useless, so repair only what can arrive in time. A small buffer smooths uneven arrival at the cost of delay. Choppy audio ends a meeting far sooner than blurry video.

## 6
Some firewalls block direct UDP. A relay forwards traffic, adding a hop and a bandwidth bill for that share of users. Run relays in several regions to keep the added delay small.

## 7
Participants far apart each connect to a nearby server, which improves their weakest link and sends each stream across the ocean once. The two servers forward only streams that someone on the other side is watching.

## 8
Clients detect silence and join another server within seconds. Keeping little state on the server makes that possible. Recording separately means its failure never interrupts the meeting. Show the user a brief reconnecting notice rather than ending the call.
