# Lokale Pruefungen vor dem Commit: ohne Roboter, ohne Flashen. Laeuft mit GNU Make 3.81 (macOS).
# make                         Uebersicht
# make check                   Ruff, mypy, clang-format, clang-tidy, C-Code aktuell, alles uebersetzen
# make test                    pytest und GoogleTest
# make all                     check und test
# make python / c / cpp        Nur eine Sprache pruefen und testen
# make test-python / test-c / test-cpp       Nur die Tests einer Sprache
# make test-c17 / test-c23 / test-cpp17 / test-cpp20   Nur ein Sprachstandard
# make asan                    C und C++ mit ASan und UBSan testen
# make coverage                Zeilenabdeckung mit HTML-Berichten (auch coverage-python, -c, -cpp)
# make tidy                    clang-tidy: Fehlerregeln, mit ALLE=1 auch Stilhinweise aus .clang-tidy
# make test-linux              Tests zu launch_guard im Jazzy-Container (auf dem Mac uebersprungen)
# make clean                   Nur build/lokal entfernen
#
# make check SRC=amr/scripts/launch_guard.py    Eine Datei pruefen (.py, .c, .cpp, .h, .hpp)
# make test FALL=Battery                        Nur passende Testfaelle, in allen Sprachen
#
# Einmalig: python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
#           brew install cmake googletest llvm

.DEFAULT_GOAL := help
JOBS ?= 8
MAKEFLAGS += -j$(JOBS)
FALL ?=
SRC ?=

OUT := build/lokal
TREFFER := $(OUT)/treffer
PY := .venv/bin/python
MCU := amr/mcu_firmware
IMAGE ?= amr-ros2-jazzy:latest
CLANG_FORMAT ?= $(firstword $(wildcard /opt/homebrew/opt/llvm/bin/clang-format /usr/local/opt/llvm/bin/clang-format) clang-format)
TIDY ?= $(firstword $(wildcard /opt/homebrew/opt/llvm/bin/clang-tidy /usr/local/opt/llvm/bin/clang-tidy) clang-tidy)
export PYTHONDONTWRITEBYTECODE := 1

PYTESTS := $(patsubst tests/%.py,pytest-%,$(wildcard tests/test_*.py))
COVTESTS := $(PYTESTS:pytest-%=cov-%)
TIDY_ZIELE := $(addprefix tidy-,gtest/drive_test gtest/sensor_test firmware/drive_node firmware/sensor_node)
NORMEN_c := c17 c23
NORMEN_cpp := cpp17 cpp20
NORMEN := $(NORMEN_c) $(NORMEN_cpp)
CPP_DATEIEN := $(wildcard $(MCU)/*/src/*.cpp $(MCU)/*/include/*.hpp $(MCU)/common/*.hpp \
    tests/firmware/*.cpp tests/firmware/*.h tests/firmware/*.hpp tests/gtest/*.cpp tests/gtest/*.hpp)

.PHONY: help all check test python c cpp asan clean vorbereiten test-linux
.PHONY: check-python check-c check-cpp test-python test-c test-cpp
.PHONY: ruff ruff-format mypy clang-format can-code tidy $(TIDY_ZIELE) $(PYTESTS)
.PHONY: coverage coverage-python coverage-c coverage-cpp coverage-c17 coverage-cpp17 $(COVTESTS)
.PHONY: $(foreach ziel,build test asan,$(addprefix $(ziel)-,$(NORMEN)))

help:
	@awk '/^# make / {start=1} !/^#/ {exit} start {sub(/^# ?/,""); print}' Makefile

all: check test
python: check-python test-python
c: check-c test-c
cpp: check-cpp test-cpp
asan: $(addprefix asan-,$(NORMEN))
coverage: coverage-python coverage-c coverage-cpp

vorbereiten:
	@rm -rf build/lokal/treffer build/lokal/coverage/daten build/lokal/tidy
	@mkdir -p $(TREFFER) $(OUT)/pytest $(OUT)/coverage/daten $(OUT)/tidy/gtest $(OUT)/tidy/firmware

# --- Pruefen ohne Ausfuehren ---
ifneq ($(strip $(SRC)),)
ifneq ($(strip $(filter-out check,$(MAKECMDGOALS))),)
$(error SRC gibt es nur mit make check SRC=Datei)
endif
knoten = $(if $(findstring sensor_node,$(SRC)),sensor_node,drive_node)
check:
	@test -f "$(SRC)" || { echo "Datei fehlt: $(SRC)"; exit 1; }
	@case "$(SRC)" in \
	  *.py) $(PY) -m ruff check "$(SRC)" && $(PY) -m ruff format --check "$(SRC)" && \
	    $(PY) -m mypy --config-file mypy.ini "$(SRC)" ;; \
	  $(MCU)/common/can/*) echo "Erzeugter Code, Quelle ist die DBC:"; ./scripts/can_generate.sh --check ;; \
	  $(MCU)/*/src/*.cpp) $(CLANG_FORMAT) --dry-run --Werror "$(SRC)" && \
	    echo "Format ok. Uebersetzen: cd $(MCU)/$(knoten) && pio run -e $(knoten)" ;; \
	  tests/*.h|tests/*.hpp|tests/*.cpp) $(CLANG_FORMAT) --dry-run --Werror "$(SRC)" && \
	    env -u MAKEFLAGS -u MFLAGS $(MAKE) --no-print-directory SRC= build-c17 build-cpp17 ;; \
	  *.h|*.hpp|*.c|*.cpp) $(CLANG_FORMAT) --dry-run --Werror "$(SRC)" && \
	    c++ -std=c++17 -Wall -Wextra -Werror -fsyntax-only -Itests/firmware -I$(MCU)/common \
	      -I$(MCU)/$(knoten)/include -include "$(SRC)" -x c++ /dev/null && echo "$(SRC): ok" ;; \
	  *) echo "Bitte eine Datei mit .py, .c, .cpp, .h oder .hpp angeben."; exit 1 ;; \
	esac
else
check: check-python check-c check-cpp
endif

check-python: ruff ruff-format mypy
check-c: can-code $(addprefix build-,$(NORMEN_c))
check-cpp: clang-format tidy $(addprefix build-,$(NORMEN_cpp))

ruff:
	@$(PY) -m ruff check amr scripts tests
ruff-format:
	@$(PY) -m ruff format --check amr scripts tests
mypy:
	@$(PY) -m mypy --config-file mypy.ini
clang-format:
	@$(CLANG_FORMAT) --dry-run --Werror $(CPP_DATEIEN) && echo "clang-format: $(words $(CPP_DATEIEN)) Dateien ok"
can-code:
	@./scripts/can_generate.sh --check

# Bei diesen Fehlerregeln bricht make ab. Ausgenommen sind Regeln, die am Bestand nur Stil melden,
# exception-escape (main der Pruefprogramme) und type-promotion (cos und sin der Odometrie).
# Geprueft werden die Header der Firmware, main.cpp braucht die Xtensa-Toolchain.
TIDY_REGELN := -*,clang-analyzer-*,performance-*,bugprone-*,-bugprone-signed-bitwise,$\
    -bugprone-easily-swappable-parameters,-bugprone-narrowing-conversions,$\
    -bugprone-reserved-identifier,-bugprone-implicit-widening-of-multiplication-result,$\
    -bugprone-exception-escape,-performance-type-promotion-in-math-fn
ALLE ?=
tidy: $(TIDY_ZIELE)
	@$(if $(ALLE),cat $(OUT)/tidy/*/*.log | grep -E 'warning:' | sed 's#$(CURDIR)/##' | sort -u > $(OUT)/tidy/befunde.txt; \
	  sed 's/.*\[//; s/\]$$//' $(OUT)/tidy/befunde.txt | sort | uniq -c | sort -rn; \
	  echo "Einzeln: $(OUT)/tidy/befunde.txt",echo "clang-tidy: Firmware-Header ok")
$(TIDY_ZIELE): tidy-%: build-cpp17 | vorbereiten
	@log=$(OUT)/tidy/$*.log; \
	$(TIDY) --quiet -p $(OUT)/cpp17-debug $(if $(ALLE),,--checks='$(TIDY_REGELN)' --warnings-as-errors='*') \
	  $(if $(shell command -v xcrun),--extra-arg=-isysroot$(shell xcrun --show-sdk-path)) \
	  tests/$*.cpp > $$log 2>&1 || { cat $$log; exit 1; }

# --- Tests ---
# Jede Testdatei und jeder Sprachstandard laeuft als eigenes Ziel, make startet sie gleichzeitig.
# Ohne Fehler erscheint eine Zeile je Ziel, sonst die ganze Ausgabe.
test: $(PYTESTS) $(addprefix test-,$(NORMEN))
test-python: $(PYTESTS)
test-c: $(addprefix test-,$(NORMEN_c))
test-cpp: $(addprefix test-,$(NORMEN_cpp))

# Mit FALL darf ein einzelnes Ziel leer ausgehen, der ganze Aufruf nicht.
test test-python test-c test-cpp:
	@test -n "$$(ls $(TREFFER))" || { echo "Kein Test passt zu FALL=$(FALL)"; exit 1; }
leer = $(if $(FALL),$(if $(filter $@,$(MAKECMDGOALS)),{ echo "Kein Test passt zu FALL=$(FALL)"; exit 1; },exit 0),{ cat $$log; exit 1; })

$(PYTESTS): pytest-%: | vorbereiten
	@log=$(OUT)/pytest/$*.log; \
	$(PY) -m pytest -q -rfEs -p no:cacheprovider tests/$*.py $(if $(FALL),-k "$(FALL)") > $$log 2>&1; \
	code=$$?; case $$code in \
	  0) touch $(TREFFER)/$@; \
	     printf '%-28s %s\n' "$*" "$$(tail -1 $$log)$$(sed -n 's/^SKIPPED[^:]*:[0-9: ]*/ · /p' $$log | sort -u | tr -d '\n')" ;; \
	  5) $(leer) ;; \
	  *) cat $$log; exit $$code ;; \
	esac

norm = $(lastword $(subst -, ,$@))
modus = $(or $(filter asan coverage,$(firstword $(subst -, ,$@))),debug)
bau = $(OUT)/$(norm)-$(modus)
define uebersetzen
	@mkdir -p $(bau); log=$(bau)/bau.log; \
	{ cmake -S tests/gtest -B $(bau) -DNORM=$(norm) -DMODUS=$(modus) && \
	  cmake --build $(bau) --parallel 2; } > $$log 2>&1 || { cat $$log; exit 1; }
endef
# ctest darf MAKEFLAGS nicht sehen: Es schaltet sonst die Job-Pipe von make auf nicht blockierend,
# und GNU Make 3.81 bricht mit "read jobs pipe" ab (9 von 12 Laeufen).
define ausfuehren
	@log=$(bau)/test.log; \
	if env -u MAKEFLAGS -u MFLAGS ctest --test-dir $(bau) --output-on-failure --no-tests=error $(if $(FALL),-R "$(FALL)") > $$log 2>&1; then \
	  touch $(TREFFER)/$@; printf '%-28s %s\n' "$@" "$$(grep 'tests passed' $$log)"; \
	elif grep -q 'No tests were found' $$log; then $(leer); \
	else cat $$log; exit 1; fi
endef

$(addprefix build-,$(NORMEN)):
	$(uebersetzen)
	@echo "$@ ok"
$(addprefix test-,$(NORMEN)): test-%: build-% | vorbereiten
	$(ausfuehren)
$(addprefix asan-,$(NORMEN)): | vorbereiten
	$(uebersetzen)
	$(ausfuehren)

# --- Zeilenabdeckung ---
# Python: je Testdatei eigene Messdaten, danach zusammengefuehrt.
COV := $(OUT)/coverage
$(COVTESTS): cov-%: | vorbereiten
	@log=$(OUT)/pytest/$@.log; $(PY) -m coverage run --data-file=$(COV)/daten/$* --source=amr/scripts,scripts \
	  -m pytest -q -rfEs -p no:cacheprovider tests/$*.py > $$log 2>&1 || { cat $$log; exit 1; }
coverage-python: $(COVTESTS)
	@$(PY) -m coverage combine -q --data-file=$(COV)/python.dat $(COV)/daten/*
	@$(PY) -m coverage html -q --data-file=$(COV)/python.dat -d $(COV)/python
	@$(PY) -m coverage report --data-file=$(COV)/python.dat --skip-empty --sort=-cover | \
	  awk '$$NF == "0%" {n++; next} {print} END {print n " Skripte ohne Host-Test (0 %)"}'
	@echo "$(COV)/python/index.html"

# C und C++ mit den Werkzeugen von Xcode, je Knoten ein Bericht: Beide haben eine Klasse TwaiCan.
coverage-c: coverage-c17
coverage-cpp: coverage-cpp17
coverage-c17 coverage-cpp17:
	$(uebersetzen)
	@set -e; for n in $(if $(filter c17,$(norm)),can_code,drive sensor); do \
	  profile=; objekte=; \
	  for p in $(bau)/$${n}_test $(bau)/$${n}_node; do \
	    test -x $$p || continue; \
	    LLVM_PROFILE_FILE=$$p.profraw $$p > $$p.log 2>&1 || { cat $$p.log; exit 1; }; \
	    profile="$$profile $$p.profraw"; objekte="$$objekte $${objekte:+-object }$$p"; \
	  done; \
	  xcrun llvm-profdata merge -sparse $$profile -o $(bau)/$$n.profdata; \
	  o="$$objekte -instr-profile=$(bau)/$$n.profdata -ignore-filename-regex=$(if $(filter c17,$(norm)),tests,(tests|common/can))/"; \
	  { xcrun llvm-cov show $$o -format=html -output-dir=$(COV)/$$n && \
	    xcrun llvm-cov report $$o -show-region-summary=0 -show-branch-summary=0 > $(COV)/$$n.txt; } \
	    2> $(bau)/$$n.log || { cat $(bau)/$$n.log; exit 1; }; \
	  grep -E '%|^Filename' $(COV)/$$n.txt; \
	  echo "$(COV)/$$n/index.html"; \
	done

# launch_guard liest /proc. cantools fehlt im Image, deshalb ohne conftest.py. Die Dateien kommen per
# tar: Ein eingebundenes Verzeichnis liefert unter Docker Desktop kurz nach dem Speichern alte Staende.
test-linux:
	@COPYFILE_DISABLE=1 tar --no-xattrs -cf - amr/scripts/launch_guard.py tests/test_launch_guard.py | \
	docker run --rm -i --network none --entrypoint bash $(IMAGE) -c '\
	  mkdir /tmp/repo && cd /tmp/repo && tar xf - || exit 1; \
	  t="python3 -m pytest -p no:cacheprovider --noconftest -q"; export t PYTHONDONTWRITEBYTECODE=1; \
	  $$t --collect-only tests/test_launch_guard.py 2>/dev/null | grep :: > /tmp/faelle; \
	  test -s /tmp/faelle || { echo "Keine Tests gefunden"; exit 1; }; \
	  xargs -P 4 -I{} bash -c "o=\$$(\$$t \"{}\" 2>&1) && echo \"ok {}\" || { echo \"\$$o\"; exit 1; }" < /tmp/faelle'

clean:
	@rm -rf build/lokal
