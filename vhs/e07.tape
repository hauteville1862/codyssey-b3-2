# B3-2 E07 시연 녹화: 길이와 형식 규칙
# 저장소가 ~/codyssey-b3-2 에 있어야 한다. vhs/ 에서 `vhs e07.tape` 로 실행한다.
# E04 뒤에 찍는다. AI 호출 없음.

Output e07.mp4

Require python3

Set Shell "bash"
Set FontSize 20
Set FontFamily "D2Coding"
Set Width 1280
Set Height 1060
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

Type "# 1/2 형식 검사: 좋은 예와 나쁜 예 32가지" Enter
Sleep 500ms
Type `python3 ~/codyssey-b3-2/eval/format_cases.py` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e07-1-format-cases.png
Sleep 1s

Hide
Type "clear" Enter
Wait
Show

Type "# 2/2 옵션을 잘못 입력하면 종료 코드 2" Enter
Sleep 500ms
Type `python3 ~/codyssey-b3-2/main.py pr -temperature 1.5` Enter
Wait@90s
Sleep 2s
Type `echo $?` Enter
Wait@90s
Sleep 2s
Sleep 2s
Screenshot screenshots/e07-2-exit2.png
Sleep 1s
