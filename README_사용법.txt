Another Century's Episode R 한국어 패치 v20260826
대상: PS3 일본판 BLJS10081, PS3_GAME 폴더(디스크 이미지) 또는 RPCS3 폴더형 게임

[설치]
1. RPCS3를 완전히 종료합니다.
2. PowerShell에서 다음 명령을 실행합니다. (경로는 실제 게임 폴더에 맞게 수정)

powershell -ExecutionPolicy Bypass -File .\install_xdelta.ps1 -TargetDir "C:\Emul\PS3\Roms\ACER\PS3_GAME\USRDIR"

- 대상 폴더는 GAMEDATA.BHD, GAMEDATA.BDT, LAUNCHDATA.BND, MISSION 폴더가
  들어 있는 USRDIR 폴더입니다.
- 원본 152개 파일의 크기·SHA-256을 먼저 검사한 뒤에만 패치를 적용합니다.
  원본이 다르면(다른 리전, 다른 버전, 이미 패치된 파일 등) 아무것도 바꾸지
  않고 중단합니다.
- 원본은 패처 폴더 아래 backup_original_날짜_시간 폴더에 자동 백업됩니다.

[상태 확인]
powershell -ExecutionPolicy Bypass -File .\verify_xdelta.ps1 -TargetDir "C:\Emul\PS3\Roms\ACER\PS3_GAME\USRDIR"

[백업 복구]
powershell -ExecutionPolicy Bypass -File .\restore_xdelta_backup.ps1 -TargetDir "C:\Emul\PS3\Roms\ACER\PS3_GAME\USRDIR" -BackupDir ".\backup_original_날짜_시간"

[캐시 관련 안내]
패치 전 상태의 SPU 캐시가 남아 있으면 화면이 정상적으로 나오지 않을 수
있습니다. 이런 증상이 보이면 RPCS3의 SPU 캐시(Remove SPU Cache, 또는
dev_hdd1\caches\BLJS10081_ 폴더 삭제)를 지우고 다시 실행하세요.
PPU/셰이더 캐시, 세이브, savestate는 지우지 않아도 됩니다.

주의: 패치 후 RPCS3 저장 상태(Save State)로 이어하지 마세요.
저장 상태는 패치 전 폰트/텍스트를 메모리에 그대로 들고 있을 수 있습니다.
정상 부팅 후 게임 내부 세이브를 사용하세요.

[번역 범위]
- 미션 대사 전체: 1~20화 본편 + 챌린지/QA 미션(M30/M35/M90/M91/M92/M99 계열)
- 메뉴/UI 전 화면, 파일럿·오퍼레이터 이름(짧은 호칭/전체명)
- 인게임 대사창 화자명, 게임 종료·튜토리얼 종료 등 확인창
- 11개 참전작 도입부 연표(폴리곤 프롤로그) 212건
- 메뉴 폰트(Scaleform, 한글 글리프 추가), HUD 폰트

[알려진 제한]
- 텍스처(이미지)에 그려진 일본어 문자는 이번 버전에서 다루지 않았습니다.
- 오프닝 등 PAM 동영상에 삽입된 일본어 자막은 다루지 않았습니다.
  (MOVIE/PROLOGUE/MOVPROLOGUE.PAM)

[검증]
- xdelta 152개를 원본에 역적용해 패치본 SHA-256과 전량 일치 확인
  (round-trip 검증, manifest.json에 파일별 원본/패치본 해시 기록)
- 수정하지 않은 MISSION 파일 12개는 원본과 바이트 단위로 동일
- 실제 RPCS3(Vulkan) 부팅으로 크래시 없이 정상 실행되는 것을 확인

원본/패치본 SHA-256 전체 목록은 manifest.json과 SHA256SUMS.txt를
참고하세요.
