# B3-2 E02 시연 녹화: PR 제목과 본문 출력
# 저장소가 ~/codyssey-b3-2 에 있어야 한다. vhs/ 에서 `vhs e02.tape` 로 실행한다.
# E04 뒤에 찍는다. AI_API_KEY 환경변수가 필요하고 AI를 호출한다.

Output e02.mp4

Require python3

Set Shell "bash"
Set FontSize 20
Set FontFamily "D2Coding"
Set Width 1280
Set Height 900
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

Type "# PR 제목과 본문 초안 생성" Enter
Sleep 500ms
Type `python3 ~/codyssey-b3-2/main.py pr` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e02-1-pr.png
Sleep 1s
