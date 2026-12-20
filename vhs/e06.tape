# B3-2 E06 시연 녹화: 옵션에 따른 출력 차이
# 저장소가 ~/codyssey-b3-2 에 있어야 한다. vhs/ 에서 `vhs e06.tape` 로 실행한다.
# E02 뒤에 찍어 기본값 결과와 비교한다. AI_API_KEY 환경변수가 필요하고 AI를 호출한다.

Output e06.mp4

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

Type "# 1/2 max-tokens 100: 중간에 잘리고 종료 코드 2" Enter
Sleep 500ms
Type `python3 ~/codyssey-b3-2/main.py pr -max-tokens 100` Enter
Wait@90s
Sleep 2s
Type `echo $?` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e06-1-max-tokens-100.png
Sleep 1s

Hide
Type "clear" Enter
Wait
Show

Type "# 2/2 temperature 1: 표현과 자세함이 달라짐" Enter
Sleep 500ms
Type `python3 ~/codyssey-b3-2/main.py pr -temperature 1` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e06-2-temperature-1.png
Sleep 1s
