@echo off
chcp 65001 >nul
cd /d "%~dp0"
set LOG=%~dp0publish_log.txt
echo Журнал публикации на GitHub> "%LOG%"

set GIT=git
git --version >nul 2>&1
if not errorlevel 1 goto have_git
set GIT=
if exist "%ProgramFiles%\Git\cmd\git.exe" set GIT="%ProgramFiles%\Git\cmd\git.exe"
if defined GIT goto have_git
if exist "%ProgramFiles%\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe" set GIT="%ProgramFiles%\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe"
if defined GIT goto have_git
echo ОШИБКА: программа Git не найдена. Установите Git for Windows с сайта git-scm.com/download/win и запустите этот файл снова.>> "%LOG%"
goto done

:have_git
set URL=
set /p URL=<github_url.txt
if not defined URL (
  echo ОШИБКА: файл github_url.txt пустой. Впишите в него адрес репозитория.>> "%LOG%"
  goto done
)
echo Адрес репозитория: %URL%>> "%LOG%"
%GIT% init >> "%LOG%" 2>&1
%GIT% add . >> "%LOG%" 2>&1
%GIT% -c user.name="Daria Neuymina" -c user.email="dariana140@users.noreply.github.com" commit -m "Bug tracker admin panel (Flask)" >> "%LOG%" 2>&1
%GIT% branch -M main >> "%LOG%" 2>&1
%GIT% remote remove origin >nul 2>&1
%GIT% remote add origin %URL% >> "%LOG%" 2>&1
echo Отправляю на GitHub. Если откроется окно браузера, войдите в свой аккаунт GitHub и разрешите доступ.
set GIT_TERMINAL_PROMPT=0
echo Попытка 1: вход через менеджер учётных данных>> "%LOG%"
%GIT% -c credential.helper= -c credential.helper=manager push -u origin main >> "%LOG%" 2>&1
if not errorlevel 1 goto push_ok
echo Попытка 2: заменить содержимое репозитория на GitHub (там были лишние файлы)>> "%LOG%"
%GIT% -c credential.helper= -c credential.helper=manager push --force -u origin main >> "%LOG%" 2>&1
if not errorlevel 1 goto push_ok
if not exist github_token.txt goto push_failed
set TOKEN=
set /p TOKEN=<github_token.txt
if not defined TOKEN goto push_failed
echo Попытка 3: токен из файла github_token.txt>> "%LOG%"
%GIT% push --force -u https://dariana140:%TOKEN%@github.com/dariana140/bugtracker_admin.git main >> "%LOG%" 2>&1
if errorlevel 1 goto push_failed
:push_ok
set WEB=%URL:.git=%
echo ГОТОВО. Проект загружен: %WEB%>> "%LOG%"
goto done

:push_failed
echo ОШИБКА при отправке. Прочитайте строки выше. Частые причины: репозиторий не создан, в нём уже есть файлы или не выполнен вход в GitHub.>> "%LOG%"

:done
start "" notepad "%LOG%"
