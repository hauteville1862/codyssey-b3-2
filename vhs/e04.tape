# B3-2 E04 시연 녹화: 변경 사항이 없을 때
# 저장소가 ~/codyssey-b3-2 에 있어야 한다. vhs/ 에서 `vhs e04.tape` 로 실행한다.
# 가장 먼저 찍는다. 연습용 저장소 ~/b3-2-demo 를 만든다(이미 있으면 먼저 지운다). AI 호출 없음.

Output e04.mp4

Require python3

Set Shell "bash"
Set FontSize 20
Set FontFamily "D2Coding"
Set Width 1280
Set Height 720
Set Padding 30
Set TypingSpeed 60ms

Hide
Type `mkdir ~/b3-2-demo && cd ~/b3-2-demo` Enter
Wait
Type `git init -q -b fix/coupon-price` Enter
Wait
Type `printf 'def final_price(price, coupon):\n    return price + coupon\n' > cart.py` Enter
Wait
Type `git add cart.py` Enter
Wait
Type `git -c user.name=demo -c user.email=demo@example.com commit -q -m init` Enter
Wait
Type "clear" Enter
Wait
Show

Type "# 변경이 없으면 안내만 하고 종료 (AI 호출 0회)" Enter
Sleep 500ms
Type `git status --short` Enter
Wait@90s
Sleep 2s
Type `python3 ~/codyssey-b3-2/main.py commit` Enter
Wait@90s
Sleep 2s
Type `echo $?` Enter
Wait@90s
Sleep 2s
Type `python3 ~/codyssey-b3-2/main.py pr` Enter
Wait@90s
Sleep 2s
Type `echo $?` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e04-1-no-change.png
Sleep 1s
