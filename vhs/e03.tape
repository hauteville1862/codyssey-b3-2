# B3-2 E03 시연 녹화: API Key가 없을 때
# 저장소가 ~/codyssey-b3-2 에 있어야 한다. vhs/ 에서 `vhs e03.tape` 로 실행한다.
# E04 뒤에 찍는다. AI 호출 없음.

Output e03.mp4

Require python3

Set Shell "bash"
Set FontSize 20
Set FontFamily "D2Coding"
Set Width 1280
Set Height 720
Set Padding 30
Set TypingSpeed 60ms

Hide
Type `cd ~/b3-2-demo` Enter
Wait
Type `printf 'def final_price(price, coupon):\n    return price - coupon\n' > cart.py` Enter
Wait
Type "clear" Enter
Wait
Show

Type "# API Key 없이 실행하면 오류를 알리고 종료 코드 1" Enter
Sleep 500ms
Type `git status --short` Enter
Wait@90s
Sleep 2s
Type `AI_API_KEY= python3 ~/codyssey-b3-2/main.py commit` Enter
Wait@90s
Sleep 2s
Type `echo $?` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e03-1-no-key.png
Sleep 1s
