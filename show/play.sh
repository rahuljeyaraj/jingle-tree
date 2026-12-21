#!/bin/bash
# On the Pi: plays a scene as a process of its own, so that a closed window or lost Wi-Fi on the PC cannot stop it halfway (the motors would go off and the tree drop).
#   play.sh ceremony [--part 11 17]    play.sh down
cd ~/motion || exit 1; P=~/venv/bin/python
exec 9>play.lock; flock -n 9 || { echo "It is still playing. Wait until it has finished."; exit 1; }
[ "$1" = down ] && { $P jingle_dance.py --down 9>&-; exit; }
setsid $P jingle_dance.py --scene "$1" --music "${@:2}" > play.log 2>&1 < /dev/null 9>&- &
pid=$!
for i in $(seq 400); do grep -q '^Done' play.log && break; kill -0 $pid 2> /dev/null || { sleep .2; break; }; sleep .25; done
if grep -q '^Done' play.log; then echo "Finished. The tree is standing."; else echo "It did not finish. The last messages:"; tail -5 play.log; exit 1; fi
