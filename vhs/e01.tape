# B3-2 E01 시연 녹화: 커밋 메시지 출력
# 저장소가 ~/codyssey-b3-2 에 있어야 한다. vhs/ 에서 `vhs e01.tape` 로 실행한다.
# E04 뒤에 찍는다. AI_API_KEY 환경변수가 필요하고 AI를 호출한다.

Output e01.mp4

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
Type `git restore cart.py` Enter
Wait
Type "clear" Enter
Wait
Show

Type "# 1/2 버그를 고치고 변경 확인" Enter
Sleep 500ms
Type `printf 'def final_price(price, coupon):\n    return price - coupon\n' > cart.py` Enter
Wait@90s
Sleep 2s
Type `git --no-pager diff` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e01-1-diff.png
Sleep 1s

Hide
Type "clear" Enter
Wait
Show

Type "# 2/2 커밋 메시지 생성" Enter
Sleep 500ms
Type `python3 ~/codyssey-b3-2/main.py commit` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e01-2-commit.png
Sleep 1s
