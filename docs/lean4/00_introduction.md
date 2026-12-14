# Lean으로 수학 라이브러리 만들기

AI가 진행하는 모든 수학 공식은 Lean4로 증명하고 있습니다. Lean4는 꽤 재미있는 언어이나 적절한 Tutorial이나 예제가 마땅치않아, 엔지니어 입장에서 활용처를 찾아가며 쓸 수 있는 방법으로 소개를 하고자 합니다.

## Lean4 설치

Lean4는 vscode extension을 설치하면 바로 사용하실 수 있습니다. 또는 Playground를 제공합니다. 

- vscode extension : https://marketplace.visualstudio.com/items?itemName=leanprover.lean4
- playground :  https://live.lean-lang.org/


vscode에 extension을 설치하고 lean 개발을 위해 원하는 폴더를 만들고 아무 lean 파일이나 만들면 elan이 없다고 설치하라고 합니다. 다음과 같은 폴더에 elan이 설치가 됩니다. elan은 lean의 버젼 관리자입니다.

```bash
%USERPROFILE%\.elan
```

해당 경로를 환경 변수에 등록해주세요. 이제 실제 lean을 설치하라고 팝업이 나옵니다. 설치해줍시다. 설치가 다 되었다면 아래의 명령어를 통해 현재 폴더를 프로젝트 폴더로 만들 수 있습니다.

```bash
lake init
```

## 필요한 사람을 위한 Mathlib 우회 설치

lean4를 본격적으로 사용하기 위해선 수 많은 수학자들이 작성해놓은 증명들을 활용하는 것이 좋습니다. 그 라이브러리가 Mathlib 이며 playground에는 내장이 되어 있으며 vscode에서는 손쉽게 자동으로 설치가 가능합니다.

개인적으로 사내 개발 환경이라 방화벽 등 때문에 Mathlib를 설치하기 어렵다면 github에서 직접 다운로드 받아서 진행하는 방법이 존재하지만, 그 방법을 수행해본 입장에선 별로 추천드릴 수는 없습니다. 왜냐하면 Lean과 Mathlib 버젼 업그레이드도 어렵기 때문입니다. 또한 어차피 Mathlib이 프로젝트에 의존하고 있어서 프로젝트 별로 다운로드 받아야하는 번거로움이 있기 때문입니다.

번거로움을 무릎쓰고 회피하려는 분들은 해당 방법을 따라하시면 됩니다. Terminal에 **Proxy 설정**을 하고 프로젝트 폴더를 만들고 직접 git clone을 진행합니다. 

```bash
git clone https://github.com/leanprover-community/mathlib4.git
```

lakefile.toml 파일에 다음과 같은 내용을 추가합니다.

```toml
[[require]]
name ="mathlib"
path = "./mathlib4"
```

다음과 같은 명령어를 연속으로 수행합니다. 순서대로 종속성 업데이트, 빠른 로딩을 위한 캐시 가져오기, 빌드 순입니다. 단순히 수식만 계산할거면 빌드는 진행하지 않아도 됩니다.

```bash
lake update
lake exe cache get
lake build
```

Mathlib는 의존성이 굉장히 강해서 lean의 다른 버젼을 설치할 수도 있습니다.