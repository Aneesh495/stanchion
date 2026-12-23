# Stanchion: Intelligent EV Charging Station Controller & Energy Management System
# Root Build Automation Makefile

CC ?= clang
CFLAGS ?= -O2 -Wall -Wextra -Wno-unused-parameter -Iinclude -Ivendor/berry/src -Ivendor/berry/default
LDFLAGS ?= -lm

BERRY_DIR = vendor/berry
BIN_DIR = bin
BUILD_DIR = build

# The bundled interpreter runs scripts, not a line-editing REPL.
BERRY_CFLAGS ?= -Wall -Wextra -std=c99 -O2
BERRY_LIBS ?= -lm
ifeq ($(shell uname -s),Linux)
    BERRY_LIBS += -ldl
endif

BERRY_BIN = $(BIN_DIR)/berry
STANCHION_BIN = $(BIN_DIR)/stanchion

BERRY_SRCS = $(wildcard $(BERRY_DIR)/src/*.c)
BERRY_DEFAULT_SRCS = $(BERRY_DIR)/default/be_modtab.c $(BERRY_DIR)/default/be_port.c
BERRY_HEADERS = $(wildcard $(BERRY_DIR)/src/*.h $(BERRY_DIR)/default/*.h)
BERRY_BUILD_INPUTS = $(BERRY_SRCS) $(BERRY_HEADERS) $(wildcard $(BERRY_DIR)/default/*.c) $(BERRY_DIR)/Makefile
HOST_SRCS = src/stanchion_host.c
HOST_HEADERS = $(wildcard include/*.h)

.PHONY: all clean test check run

all: $(BERRY_BIN) $(STANCHION_BIN)

$(BIN_DIR):
	mkdir -p $(BIN_DIR)

$(BERRY_BIN): $(BERRY_BUILD_INPUTS) | $(BIN_DIR)
	@echo "[Building Berry interpreter...]"
	@$(MAKE) -C $(BERRY_DIR) CFLAGS="$(BERRY_CFLAGS)" LIBS="$(BERRY_LIBS)"
	@cp $(BERRY_DIR)/berry $(BERRY_BIN)
	@echo "[Berry binary built: $(BERRY_BIN)]"

$(STANCHION_BIN): $(HOST_SRCS) $(HOST_HEADERS) $(BERRY_SRCS) $(BERRY_DEFAULT_SRCS) $(BERRY_HEADERS) | $(BIN_DIR)
	@echo "[Compiling Stanchion native host...]"
	@$(CC) $(CFLAGS) $(HOST_SRCS) $(BERRY_SRCS) $(BERRY_DEFAULT_SRCS) $(LDFLAGS) -o $(STANCHION_BIN)
	@echo "[Stanchion binary built: $(STANCHION_BIN)]"

test: all
	@echo "[Running test suites...]"
	@python3 scripts/run_tests.py

check:
	@echo "[Checking em-dash constraints...]"
	@python3 scripts/verify_no_em_dash.py
	@echo "[Checking lines of code...]"
	@python3 -m unittest discover -s scripts -p test_check_loc.py
	@python3 scripts/check_loc.py

run: all
	@./$(STANCHION_BIN) station/main.be

clean:
	@echo "[Cleaning build artifacts...]"
	@rm -rf $(BIN_DIR) $(BUILD_DIR)
	@$(MAKE) -C $(BERRY_DIR) clean
	@echo "[Clean completed]"
