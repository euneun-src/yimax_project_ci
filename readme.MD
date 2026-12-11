# 전체 인프라 파악

<<< tf-step5 >>>
# 목표 시스템
## v1
- infrastructure engineering : 운영 가능한 인프라 구축
```
# 키워드 중심
terraform -> production aws -> 3-tier -> multi az(멀티존) -> ALB(어플리케이션 로드밸런서) -> ASG(오토스케일링그룹) -> RDS

# 접속
SSM System Manager 적용 -> ec2 접속 -> pem 배제 (보안 강화)
```

## v2
- platform engineering : 컨테이너 플랫폼 구축 -> 쿠버네티스 기반으로 전체 재구성
```
terraform -> EKS -> `Container` -> deployment -> service -> ingress
```

## v3
- Devops : CI/CD
- GitOps 구성
```
Github -> Githb Action : CI / ArgoCD : CD -> ECR/EKS 관여
```

## v4
- Obserability : 운영 및 모니터링, 대시보드
```
프로메테우스, 그라파나 => 매트릭 구성 => 알림(슬렉 연결등) => 관제
```


# infrastructure engineering
- 운영 가능한 인프라 구축
- 특징
    - 테라폼으로 운영 가능한 인프라 전체 구축
    - 고가용성
        - web1이 장애 발생/부하 높게 걸리면 (CPU 50% 초과) -> `ALB`가 web2로 트레픽 우회
        - 트레픽 분산 > 장애 대응 전략 
    - 확장성
        - 접속 증가/감소 -> 직접 ec2 개수 증감 (휴먼에러, 시간소요등등 문제존재) -> 자동 관리 구성(목표)
        - `ASG(Auto Scaling Group)` == 쿠버네티스 replica 개념 처리
    - 불변 인프라
        - ec2 구성 => 런치 템플릿 구성 => 신규 생성시 자동 설치 => 자동화 구성
        - 내용 변경 되었다 => 런치 템플릿 반응 => ec2 순차적 교체 => 무중단 구성 == 쿠버네티스 컨테이너 교체
    - 로드 벨런싱
        - 고가용성 목표 달성
        - 구성
            ```
            client -> web
            client -> alb(eip 연결) -> web1 or web2 : v1 버전
            -----------------------
            ingress -> service -> pod               : v2 버전 (쿠버네티스)
            ```
    - 데이터베이스
        - aws 전용 rds 서비스 사용 -> 생성시 대략 10분 전후로 소요됨
            - 한번 만들면 재사용으로 활용
    - 향후 쿠버네티스로 대체되는 구조 고려

# 구성도
- 트레픽 이동 중심 표현 -> `ec 앞에 오토스케일링, 로드벨런서 배치된다, 멀티AZ`
```
Internet (외부망, 퍼블릭, 인터넷)
   │
  IGW    (인터넷 게이트웨이) -> 멀티 az 설정
   │
Public ALB (EIP, 도메인, 퍼블릿 서브넷)
   │
WEB Auto Scaling Group (ASG, 최소 2개 구성, 확장성 조건 명시, 최대 n개)
├─ WEB EC2 / AZ-a (가용영역-a -> 서브넷 a존)
└─ WEB EC2 / AZ-c (가용영역-c -> 서브넷 c존)
   │
Internal ALB (프라이빗 서브넷, web<->was, 로드밸런싱)
   │
WAS Auto Scaling Group
├─ WAS EC2 / AZ-a
└─ WAS EC2 / AZ-c
   │
RDS MySQL Multi-AZ (고가용성, db 용량이 부족 -> 자동증가 설정-> AWS RDS 자동 처리, 활성화 하면 적용)
├─ Primary
└─ Standby
```

- 네트워크 중심 구조 -> `멀티 AZ 고려 설계`
```
vpc : 10.0.0.0/16
───────────────────────────────────────────────
ap-northeast-2a               ap-northeast-2c
───────────────────────────────────────────────
Public-A                       Public-C
  (10.0.1.0/24)                (10.0.2.0/24)
├─ Public ALB                  ├─ Public ALB
└─ (-)NAT Gateway-A            └─ (-)NAT Gateway-C

App-Private-A                  App-Private-C
  (10.0.11.0/24)                (10.0.12.0/24)
├─ WEB ASG                     ├─ WEB ASG
├─ Internal ALB                ├─ Internal ALB
└─ WAS ASG                     └─ WAS ASG

DB-Private-A                   DB-Private-C
   (10.0.21.0/24)                (10.0.22.0/24)
        └─ RDS Primary/Standby ----ㅣ       
```

# 인프라 코드 : [v]:완료, [*]:작성중
```
/tf-step5
L infra
    L [v]version.tf    : 복사. tf 버전
    L [v]provider.tf   : 복사. aws 리전
    L [*]variables.tf  : 복사후 수정. 변수 정의
    L [v]locals.tf     : 신규. 반복 값 세팅

    L [v]vpc.tf        : vpc, subnet, igw, nat gateway(x), route table/az, alb연결, rds 연결
    L [v]sg.tf         : 보안그룹, alb, web, interal alb, was, db
    L [v]alb.tf        : 로드벨런서 신규
    L [*]asg.tf        : 오토 스케일링 그룹 신규 -> 장애 발생시 대응 시나리오 반영 -> 조건 부여 
    L [*]launch_template.tf    : ec2 구성
    L [v]data.tf       : 데이터 조회 전용 
    L [v]iam.tf           : 권한, 역활, 정책, 프로필등 구성 용도
    
    L [v]userdata-web.sh.tftpl : web용 ec2에 인스턴스 생성후 즉시 실행된 쉡스크립트 (ci/cd 없어서 대체한것임)
    L [*]userdata-was.sh.tftpl : was용 ec2에 인스턴스 생성후 즉시 실행된 쉡스크립트 (ci/cd 없어서 대체한것임)
    L [*]rds.tf        : mysql 생성 
    
    
    
    
    
    L [*]outputs.tf     : 생성값, 변수등 출력

```

# 실행
```
terraform -chdir=./tf-step5/infra init
terraform -chdir=./tf-step5/infra fmt
terraform -chdir=./tf-step5/infra validate
terraform -chdir=./tf-step5/infra plan
```


# 인프라 구성 관계도 
- terraform graph => 이미지로 저장(png|svg) => 관계도 시각화
```
# graphviz 설치 (cmd)
winget install --id Graphviz.Graphviz -e
# 맥
brew install graphviz

# 설치 확인
dot -V
```


<<< tf-step6 >>>

# 목표
- v1 버전를 기반으로 쿠버네티스 도입 -> 리팩토리 진행(구조 전면 조정)
- 쿠버네티스
    - 구성
        - 디테일하게 직접 전체 구성
            - 온프레미스, 클라우드내 커스텀 구성 
        - [v] audo mode(관리파트)를 기반 + 데이터파트 직접 구성
            - EKS, ECR를 활용 + IaC 적용 구성

# 쿠버네티스
- 컨테이너를 여러 서버에 배치, 장애 발생시 복구, 트레픽에 따라 컨테이너 확장/감소하는 시스템
- 수많은 컨테이터화된 애플리케이션의 배포, 확장, 관리를 자동화 하는 오픈소스 기반의 `컨테이너 오케이스트레이션 표준 플랫폼`
- 클러스터 단위로 작동
    - aws eks에서 쿠버네티스 1개 생성 > 클러스터 하나 생성
        - 구성
            - 컨트롤 플레인 (마스터 노드) > 전체 클러스터의 두되 역활 > auto mode 사용시 자동구성
            - 데이터 플레인 (워커   노드) > 실제 컨테이너 어플리케이션 구동/실제 일을 하는 역활 > auto mode 사용시 집중적 커스텀 영역

# 쿠버네티스 구조
- 쿠버네티스 중심 기반 구성
![쿠버네티스 중심 기반 구성](./쿠버네티스구조_2.png)

- AWS EKS 중심 기반 구성
![AWS EKS 중심 기반 구성](./쿠버네티스구조_1.png)

# 트레픽 흐름도
```
                         Internet
                            │
                            ▼
                 AWS Application Load Balancer
                            │
                      Kubernetes Ingress
                            │
                            ▼
                    WEB Service(ClusterIP)
                            │
                ┌───────────┴───────────┐
                ▼                       ▼
          WEB Pod 1                 WEB Pod 2
        Nginx Container           Nginx Container
                │
                └───────────┬───────────┘
                            │
                            ▼
                    WAS Service(ClusterIP)
                            │
                ┌───────────┴───────────┐
                ▼                       ▼
          WAS Pod 1                 WAS Pod 2
        FastAPI Container         FastAPI Container
                │                       │
                └───────────┬───────────┘
                            │
                            ▼
                     Amazon RDS MySQL
                      Multi-AZ 구성
```

# 개별 요소 역활
- Control Plane : 마스터 노드
- Data Plane : 워커 노드(Worker Node)

| Kubernetes      | AWS에서 실제 반영되는 대상          | 역할                   |
| --------------- | ------------------------- | -------------------- |
| 두뇌 - Control Plane  |  |  |
| Control Plane   | EKS 관리 영역                 | API, 스케줄링, 상태 관리     |
|    | API Server    | kubectl(CLI 명령어)·YAML(구성플랜) 요청(명령) 접수  |
|    | Scheduler     | Pod가 실행될 Node 결정 - 요청에 대한 처리 누가 할지 (노드 선택)  |
|    | Controller    | 원하는 상태와 실제 상태 비교 - 차이가 있으면 반영  |
|    | etcd          | 클러스터 선언·상태 저장  |
| Auto Mode       | EKS 관리 기능                 | Node 생성·축소와 네트워크 자동화, 컨트롤 플레인 역활 담당 |
| 클러스터 - Data Plane |  |  |
| Cluster         | Amazon EKS                | Kubernetes 전체 환경, 1개 클러스터 내에서 namespace로 쿠버네티스 프로젝트당 리소스 논리적 격기      |
|             | Ingress         | 외부 라우팅 규칙, Application Load Balancer         |
|             | Deployment         | Pod 개수·버전·복구 관리         |
|             | HPA · PDB         | 확장과 최소유지등 가용성 정책 <br>Kubernetes + Metrics, <br>Pod 수 자동 증가·감소 처리          |
|             | ConfigMap · Secret         | 설정과 민감정보 주입 <br> Kubernetes Secret, DB 계정 및 암호 전달         |
| Node            | Auto Mode 관리형 컴퓨팅         | Pod가 실행되는 물리적 서버, EKS에서는 EC2, AZ-a~d 까지 가용영역에 n개 배치됨         |
| Pod             | Node 내부 컨테이너              | Pod 안에는 통상 1개(필요시 n개) 컨테이너, <br/>Nginx, FastAPI 실행,<br/>Web Pod(내부에 nginx 컨테이너)    |
| Service         | Kubernetes 내부 네트워크        | 변경되는 WEB Pod를 하나의 고정 주소로 묶음 <br/>Pod 간 고정 접속 주소, WEB Service, WAS Service       |
| VPC 네트워크        | VPC/Subnet/ENI            | Node와 Pod 통신         |
| 기타 구성 | |  |
| Container Image | Amazon ECR                | WEB/WAS 이미지 저장       |
| Database        | Amazon RDS                | MySQL 데이터 저장         |

# 구조
```
/tf-step6
L apps                  : 컨테이너를 구성하는 이미지 작성용
    L web               : nginx 관련 
        L Dockerfile
        L index.html
        L nginx.conf
    L was               : fastapi 관련
        L Dockerfile
        L app.py
        L requirements.txt
L infra                 : 인프라 구성
    L [v]01_versions.tf    : 버전
    L [*]02_variables.tf   : 변수(필요시 외부 입력처리)
    L [v]03_locals.tf      : 반복, 상수, 공용
    L [v]04_providers.tf   : aws, 리전, 공용태그
    L [v]05_vpc.tf         : vpc, subnet, igw, nat(x), route table

    L [v]06_iam.tf         : eks cluster role, auto mode role 구성
    L [v]07_logging.tf     : eks 컨트롤 plane -> 발생 로그 -> cloud watch
    L [*]08_eks.tf         : 쿠버네티스 구성, Auto mode 기반

    L [v]09_security.tf    : 보안그룹
    L [v]10_ecr.tf         : web/was 이미지 저장소, 관리 정책 => ci/cd 연계
    L 11_rds.tf         : mysql, secrets manager
    L 12_output.tf      : 접속정보, 기타 정보 출력 -> 스크립트파일이 사용
    L terraform.tfvars
L k8s                   : 쿠버네티스 구성
    L app.yaml.tpl        : 인프라 구성후 참조할 리소스들 전달하기 위한 용도(템플릿) -> yaml에 전달되어 구성 완료됨

L scripts
    L apply-all.bat
    L apply-all.sh
    L destroy-all.bat
    L destroy-all.sh
    : 스크립트파일(bat|sh)    : 인프라 구성, 이미지 구성등 연계 작업용, 리소스 접속 정보등, 시작 ~> 끝까지 전체 구성 담당
```

# 쿠버네티스 도입 장점
    - 배포 표준화
        - web, was를 도커 이미지로 구성 -> 동일 이미지를 개발/테스트/운영 환경에 배포
        - 컨테이너를 사용함으로서 얻는 잇점
    - 자동 장애 복구
        - Pod가 종료(강제, 장애, 기타등등)되면 => Deployment가 새로운 Pod를 자동 생성 (`상태 유지`라는 관점)
        - Pod 내부에 컨테이너가 존재하므로, 컨테이너를 교체하는것과 같은 맥락
    - 빠른 확장
        - HPA가 트레픽, 자원 사용량 고려 => `Pod를 개수를 조절`
            - AWS 오토 스케일링 그룹의 정책 유사
    - 서비스 연결 단순화(트레픽 이동)
        - web pod 앞에 web service라는 고정 이름으로 접근
            - pod가 생성, 삭제 -> ip가 변경되더라고 web service다 앞에서 커버하여 전달
            - 오직, 대표 IP로만 접근 -> 하부는 알아서 처리(전달됨)
    - 무중단 업데이트
        - pod의 수가 항상 유지 -> 무중단
        - 업데이트 이휴, 교체 이슈 -> 무중단 구현
            - 업데이트 => 순차 교체를 진행
    - 고가용성
        - Pod가 여러개(분산) Node안에서 n개의 pod 존재가능, node가 m개 가능, multai az 구성
    - 선언형 관리
        - 서버에 직접 접속하여 관리 x
        - yaml(쿠버네티스 구성), tf(인프라구성)으로 원하는 상태(state)을 구성
        - 동적으로 세팅되는 값들이 필요하면 => 템플릿(tpl)을 사용하여 데이터 전달
    - ci/cd 연계
        - Github action, ECR, ArgoCD등 연계
        - 이미지 빌드, 배포등 전자동화 가능
    - 서비스 확장
        - web/was, db 1차 구성 => ci/cd 연계 => 모니터링기능 추가 : 동일한 방식으로 관리됨

# 절차
```
1. kubectl 설치 > C:\terraform\kubectl.exe (path 자동 설정됨)
```
    # 윈도우
    https://dl.k8s.io/release/v1.37.0/bin/windows/amd64/kubectl.exe
```
    - kubernetes control 
    - 클러스터 관리하고, 제어하기 위한 CLI 도구
    - pod/컨터이너 배포, 리소스 생성/삭제, 상태 조회, 로그 확인등 (외부에서 가능)
        ```
            kubectl(로컬PC->rest api 전달됨(https)) -> internet -> alb -> ingress -> api server(컨트롤플레인 소속) -> ...
        ```
    - 현재 스크립트에 명령어에 따른 작업들이 배치되어 있음
    - 큐브컨트롤, 큐브커틀, 쿠베씨티엘
    - k8s (k ubernete(8문자) s) -> 8글자 생략, kube(큐브)
    - 어원 => 조타수/향해사(그리스어)

2. 테라폼을 이용하여서 인프라 구성
3. 쿠버네티스 관련 app.yaml.tpl 작성
```

# 인프라 실행 점검
```
terraform -chdir=./tf-step6/infra init
terraform -chdir=./tf-step6/infra fmt
terraform -chdir=./tf-step6/infra validate
terraform -chdir=./tf-step6/infra plan
```

# iam 추가되는 권한
```
AmazonEKSClusterPolicy
AmazonEKSComputePolicy
AmazonEKSBlockStoragePolicyV2
AmazonEKSLoadBalancingPolicy
AmazonEKSNetworkingPolicy

AmazonEKSWorkerNodeMinimalPolicy
AmazonEC2ContainerRegistryPullOnly
```

# cloudwatch 로그기록
```
"api",               # API 요청
"audit",             # 누가 어떤 작업을 수행했는가 기록
"authenticator",     # AWS IAM 인증 처리        
"controllerManager", # Deployment, ReplicaSet 제어 > pod 수치/증감
"scheduler"          # Pod가 어떤 node에 배치되는가 기록
```

# ECR 저장소 rule (json 형식)
```
{
    # lifecycle 규칙 실행 우선순위
    rulePriority = 1
    # 설명
    description = "최신 이미지 10개만 유지"
    # 선택
    selection = {
        # 태그 존재여부 상관없다. 모든 이미지 대상
        tagStatus = "any"
        # 기준
        countNumber = 10
        # 저장된 이미지 개수가 기준을 초과하면 오래된 이미지를 제외->최신순
        countType = "imageCountMoreThan"
    }
    # 액선
    action = {
        # 오래된 이미지 만료시켜서 삭제
        type = "expire"
    }
}
```

# kubectl을 이용한 연결 정보 
```
# aws, kubectl를 이용하여 정보 획득
output "kubeconfig_command" {
  value = "aws eks update-kubeconfig --region ${var.aws_region} --name ${aws_eks_cluster.main.name}"
}
```


# 실행
- docker desktop 가동
- 스크립트 실행
```
# 윈도우 (ps)
./tf-step6/apply-all-v2.bat

# 맥
./tf_step6/apply-all_test.sh
```

- 생성 완료 후
# 사이트 주소 확인 => ALB 주소 획득
kubectl get ingress -n ai-cp2-05
---
address 파트 값 획득

# 브라우저
http://<address 파트 값> 접속
---

- 대시보드 확인 (리소스 생성된 결과물)

# 해제
```
# 윈도우 (ps)
./tf-step6/destroy-all.bat

```

<<< yimax_project_ci >>>

# 목표
- CI 구성
```
- 소스 변경 > push/PR >  Github Actions 작동
- 이미지 생성 => 인증(OIDC) => AWS ECR
   - 어디서 작동? Github Actions에서 제공하는 서버에서 작동 (pem 등록등 절차 필요했음)
   - pem(ec2용) 없이 대체로 처리 -> iam 엑세스키 대응할수 잇는데 git관리 x -> OIDC 사용
---
- 테라폼을 통해 인프라 구성 완료되어야 함
```
- 기존 인프라에 CI/CD를 연계하여 devops 적용

# CI Workflow
```
개발자 개발 > Push/RP (단위 구성:기능,Task,..)
                |
                ▼
         Github Actions
            L Terraform fmt/validate/apply
            
            L web docker 이미지 빌드
            L web /health 테스트
            L was python 문법 검사   <- 단위테스트처럼 점검
            L was docker 이미지 빌드
            L was /health 테스트

            L Github OIDC방식으로 AWS 임시 인증 발급 (pem x) -> CI 끝나면 소멸

            L web 이미지 ECR Push -> 태그변경 -> 상태변화 -> CD작동트리거
            L was 이미지 ECR Push -> 태그변경 -> 상태변화 -> CD작동트리거
            
            L ecr 이미지 등록 최종 확인
```

# 구조
```
|   .gitignore
|   project.bat
|   project.sh
|   readme.md
|   setup-ci.bat
|   setup-ci.sh
|   validate-ci.bat
|   validate-ci.sh
|   
+---.github
|   \---workflows
|           deploy.yml
|           
+---apps
|   +---was
|   |       app.py
|   |       Dockerfile
|   |       requirements.txt
|   |       
|   \---web
|           Dockerfile
|           index.html
|           nginx.conf
|           
+---infra
|   |   .terraform.lock.hcl
|   |   01_versions.tf
|   |   02_variables.tf
|   |   03_locals.tf
|   |   04_providers.tf
|   |   05_vpc.tf
|   |   06_iam.tf
|   |   07_logging.tf
|   |   08_eks.tf
|   |   09_security.tf
|   |   10_ecr.tf
|   |   11_rds.tf
|   |   12_output.tf
|   |   terraform.tfstate
|   |   terraform.tfstate.backup
|   |   terraform.tfvars
|                                   
\---scripts
    +---ci
    |   |   verify_ci_config.py
    |   |   
    |   +---linux
    |   |       configure-github-variables.sh
    |   |       infra-apply.sh
    |   |       setup-all.sh
    |   |       validate.sh
    |   |       verify-github.sh
    |   |       
    |   \---windows
    |           configure-github-variables.bat
    |           infra-apply.bat
    |           setup-all.bat
    |           validate.bat
    |           verify-github.bat
    |           
    +---deploy
    |   +---linux
    |   |       01-infra-apply.sh
    |   |       02-image-build-push.sh
    |   |       03-secret-sync.sh
    |   |       04-k8s-deploy.sh
    |   |       deploy-all.sh
    |   |       
    |   \---windows
    |           01-infra-apply.bat
    |           02-image-build-push.bat
    |           03-secret-sync.bat
    |           04-k8s-deploy.bat
    |           deploy-all.bat
    |           
    +---ops
    |   +---linux
    |   |       destroy.sh
    |   |       status.sh
    |   |       
    |   \---windows
    |           destroy.bat
    |           status.bat
    |           
    \---setup
        \---windows
                setup-windows-eks.ps1
```

# 세팅
## OIDC 처리 (AWS 인증 절차 변경)
- 절차
   - 기존 : iam access key or pem 활용
   - 변경 : `OIDC`
      - OpenID Connect 
      - OAuth 2.0을 기반으로 만든 사용자 인증(Authentication) 프로토콜
      - workflow
         - Github Action에서 ECR에 Push할때, 단기적 AWS 자격인증 발급받아서 로그인 수행 (만료 시간 존재)
      - 정리 (인증)
         - 로컬 PC(개발 PC) : IAM Access key 사용
         - Github action   : OIDC 사용
- workflow
```
   Github Actions
      |
      |   <- OIDC Token 발급
      |
   Github OIDC Provider
      |
      |  <- sts:AssumeRoleWithWebIdentity
      |
   Github Actions CI IAM Role
      |
      |  <- ECR Push 권한 획득 (접근 성공)
      |
   WEB ECR/WAS ECR Push
```

- 인프라 구성 추가 (OIDC)
```
L infra
   L github-actions-oidc.tf
```

- git 관련 id 조회
```
# 설치
## 윈도우        
   winget install --id GitHub.cli
## 맥        
   brew install gh
# 로그인
gh auth login
---
GitHub.com
Login with a web browser
HTTPS
Authenticate Git with your GitHub credentials? (Y/n) y
One-time code (A218-9B14) copied to clipboard
Press Enter to open https://github.com/login/device in your browser... < 엔터
브라우저 가동  -> A218-9B14 복사해서 입력 -> 엔터(동의) -> 이메일 인증코드 -> 이메일 복사 -> 입력

# 최종조회
gh api repos/본인깃이름/yimax_project_ci --jq "{owner_id: .owner.id, repository_id: .id, created_at: .created_at}"
```


# 인프라 구성 실행
```
terraform -chdir=./infra init
terraform -chdir=./infra fmt
terraform -chdir=./infra validate
terraform -chdir=./infra plan
```

# 스크립트 (bat파일은 CRLF 형식 필수 체크)
- 기본 인프라구성, 최초 ecr 푸시등 행위 초기 작업, 1회성 (인프라가 변경되면 다시 진행)
```
# project.bat deploy -> deploy-all.bat 
# -> 01-infra-apply.bat       (인프라 구성)
# -> 02-image-build-push.bat  (도커 이미지 생성 -> ecr 푸시)
# -> 03-secret-sync.bat       (비번, 보안, 시크랏 관리자 세팅)
# -> 04-k8s-deploy.bat        (쿠버네티스 구성 -> CD 저장소에 위치)
project.bat deploy

# project.sh deploy -> deploy-all.sh 
# -> 01-infra-apply.sh -> 02-image-build-push.sh -> 03-secret-sync.sh -> 04-k8s-deploy.sh
chmod +x ./project.sh
./project.sh deploy
```

# ci/CD 동작 FLOW
- ci
   - yimax_project_ci의 apps의 web/was 수정/추가개발 진행
   - yimax_project_ci에서 push/pr
   - github action 작동
      - ci 서버에서 일련의 잡 처리
         - 단위테스트, 검사 일반적인 작업
         - 이미지 생성 (태그값 업데이트) 
         - oidc 인증 발급 -> ecr 로그인
         - ecr에 새로 만든 이미지 push
         - ecr에 업로드가 완료됬는지 체크
         - yimax_project_cd 원격 저장소(github)의 특정파일(kustomization.yaml) 정보 수정(업데이트)
         - 완료

- cd
   - Argo CD가 특정 주기로 특정파일(kustomization.yaml) 감시(모니터링)
   - 변화가 감지 확인
      - ecr 이미지를 기반으로 쿠버네티스의 pod를 순차 교체함 (배포)
      - 완료

- 사용자 > 새로고침 > 업데이트 사항 확인할수 있다
   - 무중단 업데이트 성립


# OIDC 관련 공급자 반복 발급시 (트레블슈팅)
```
│ Error: creating IAM OIDC Provider: operation error IAM: CreateOpenIDConnectProvider, https response error StatusCode: 409, RequestID: 473a905e-5d37-48c0-86b1-d82a2b0f5e0c, EntityAlreadyExists: An OIDC provider with the URL https://token.actions.githubusercontent.com already exists. Review the existing providers and resolve the duplicate before trying again.
│ 
│   with aws_iam_openid_connect_provider.github_actions[0],
│   on github-actions-oidc.tf line 42, in resource "aws_iam_openid_connect_provider" "github_actions":
│   42: resource "aws_iam_openid_connect_provider" "github_actions" {

오류 발생 => false로 변경후 다시 시도
```

# 최종 연동 절차
1. 인프라 구성, 이미지 배포. rds 비번 처리, 쿠버네티스 구성
   ```
      # yimax_project_ci에서 아래 명령어 진행
      project.bat deploy
   ```
2. OIDC 발급 여부 체크
   ```
   # 공급자 정보 확인
   aws iam list-open-id-connect-providers
   ---
   {                                                                                                                
      "OpenIDConnectProviderList": [
         {
               "Arn": "arn:aws:iam::827913617635:oidc-provider/token.actions.githubusercontent.com",
               "IsTrustedIdentityPropagationEnabled": false
         }
      ]
   }
   ```
3. devops_tf_k8s_c1에서 gitaction 조정 (.github/workflows/ci.yml)
   - fmt 조정
      ```
      terraform -chdir=infra fmt -recursive
      ```
   - ci 정보 세팅
      ```
      # setup-ci.bat [OWNER/REPO] [--auto-approve]
      setup-ci.bat edu2ucoc/yimax_project_ci --auto-approve

      ./setup-ci.sh edu2ucoc/yimax_project_ci --auto-approve
      ```
3. ci.yml에 등장하는 CD쪽 엑세스 관련 정보 세팅
   - vars.CD_REPOSITORY
      - https://github.com/edu2ucoc/yimax_project_ci/settings/variables/actions
         - variables > `New Re..` 클릭
         - 입력
            ```
            CD_REPOSITORY
            ---
            edu2ucoc/yimax_project_cd
            ```
         - `add variable`


   - secrets.CD_REPOSITORY_TOKEN
      - 토큰 발급 
         ```
            GitHub 프로필
               └── Settings
                     └── Developer settings
                        └── Personal access tokens
                              └── Fine-grained tokens
                                    └── Generate new token
         ```
         - 제목, 설명, repo 지정, 만료시간
         - 퍼미션 : contents (read and write), metadata (read-only)
      - https://github.com/edu2ucoc/yimax_project_ci/settings/variables/actions      
      - Secrets > `New repo...`
      - 입력
            ```
            CD_REPOSITORY_TOKEN
            ---
            git.....
            ```
      - `add secret` 클릭

4. yimax_project_cd에서 gitaction 구성 (.github/workflows/validate.yml)

5. ci push 완료후
   - 확인
   ```
      # ci에서는 
      git rev-parse --short=12 HEAD
      ---
      d51242064cec
   ```
   - cd쪽에 /k8s/overlays/dev/kustomization.yaml
   ```
      newTag: d51242064cec
   ```

6. 중간 점검
   - pod 확인
   ```
      # 특정 네임스페이스 안에 존재하는 파드 조회
      kubectl get pods -n ai-cp2-15
      ---
      NAME                   READY   STATUS    RESTARTS   AGE
      was-544dfdcd6-c9vrk    1/1     Running   0          5h26m
      web-5b65d55664-pqmzk   1/1     Running   0          5h26m
   ```
   - Ingress, ALB 주소 획득
   ```
      kubectl get ingress -n ai-cp2-15
      ---
      NAME         CLASS   HOSTS   ADDRESS         PORTS   AGE
      public-alb   alb     *       k8s-aicp215-publical-920951631b-200278290.ap-northeast-2.elb.amazonaws.com   80      5h31m
   ```
   - 접속
   ```
      http://k8s-aicp215-publical-920951631b-200278290.ap-northeast-2.elb.amazonaws.com
      ---
      ECR 이미지는 현재 => Mode v7
      현재 접속한 페이지 화면 => Mode v1 => 최신 이미지가 pod로 교체 되지 않았다!! => Argo Cd 설치 => 배포 완성 (GitOps)
   ```

7. yimax_project_cd에서 ArgoCD 설치
   - 설치 -> 클러스터에 ns 생성하고 -> argo cd 관련 pod 생성 배포
   ```
     #cmd
     scripts\bootstrap-cd.bat edu2ucoc/yimax_project_cd
     #맥
     ./scripts/bootstrap-cd.sh edu2ucoc/yimax_project_cd
   ```
   - pod 확인
   ```
      kubectl get pods -n argocd
      ---
      NAME                                               READY   STATUS    RESTARTS   AGE
      argocd-application-controller-0                    1/1     Running   0          6m43s
      argocd-applicationset-controller-8d6865b7f-nrjr9   1/1     Running   0          6m44s
      argocd-dex-server-74bbf47cf6-gd9pm                 1/1     Running   0          6m44s
      argocd-notifications-controller-84798f79-r87js     1/1     Running   0          6m44s
      argocd-redis-79db4b8976-2k7g8                      1/1     Running   0          6m44s
      argocd-repo-server-5fcf7766cd-tkjkx                1/1     Running   0          6m44s
      argocd-server-978b68fb7-p5pfh                      1/1     Running   0          6m43s
   ```
   - argocd 대시보드 구동 > yimax_project_cd에 접근할수 있는 저장소 owner의 토큰 등록
      - 대시보드 구동
      ```
         # 윈
         scripts\open-argocd.bat
         # 맥
         ./scripts/open-argocd.sh
      ```
         - 서비스 가동 > 브라우저 자동 접속 > http라서 차단 > 고급 > localhost 접속(맨하단) 클릭
         - 로그인
            ```
               Argo CD URL      : https://localhost:8080
               Argo CD Username : admin
               Argo CD Password : QX5mmN0eXk2Haaal
            ```
         - 토큰 등록
            - 메뉴 이동
               ```
                     Settings
                     └── Repositories
                        └── CONNECT REPO
               ```
            - Via Http/Https 선택
               - 입력 > connect
               ```                  
                  Name    pat
                  Type        git
                  Project     ai-cp2-15
                  Repository URL https://github.com/edu2ucoc/yimax_project_cd.git
                  Username    edu2ucoc
                  Password    새로 발급받은 github_pat_... 전체 문자열
               ```
   - ci의 index.html 수정 푸시 > 잠시후 사이트 새로고침
   
<<< yimax_project_cd >>>
# 목표
- CD 구성
    - WEB/WAS 어플리케이션을 ArgoCD로 배포
- `ArgoCD`(GitOps를 구현하는 제품)는 kustomization.yaml을 모니터링함
    - CI에 의해서 파일이 변경되면(이미지의 태그값등) > 감지 > 쿠버네티스 명령어 -> .. -> pod 교체
    - CI와 느슨한 연결
- `GitOps`는 깃 저장소를 단일 공급원으로 삼아서 인프라, 어플리케이션 구성을 코드 형태로 관리, 배포 자동화하는 Devops 방법

# CD Workflow
```
- CI => push/PR => ... => kustomization.yaml 수정하게 진행
- ArgoCD kustomization.yaml 변화 감지 -> ... -> pod 순차 교체(배포) -> 무중단 서비스 업데이트 완성

----
개발자 push/PR
    |
    ▼
L CI 절차 진행됨
L kustomization.yaml의 태그 부분에 대한 변경 진행
L ArgoCD 자동 감지 (자체 스케줄에 의해)
L EKS Audo Mode 동기화 진행 (상태의 불일치 맞추는 과정)
L Pod 업데이트 순차 교체 진행
```

# 쿠버네티스 구성
- 변화된점
- 기능별로 yaml 구성 -> kustomization.yaml으로 전체 리소스 등록
- /k8s/overlay/dev/kustomization.yaml
  - argo cd가 `원격 저장소`에서 변화됨을 감지하는 모니터링 대상임
    - CI에서 PUSH/PR 완료되면 cd 원격 저장소의 kustomization.yaml 엑세스하여
    - 이미지의 태그값을 갱신 -> Argo CD 감지 -> 배포 진행 -> Pod 순차 교체
  - 저장소의 이미지의 태그값 관찰함 