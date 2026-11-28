# A trusted checkout/toolchain is still required; do not print source contents.
find_package(Git REQUIRED)
set(expected_revision 594a44291086dcc7cef06cabec4c0b47afd674c0)
execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${D2FA_BORINGSSL_SOURCE}" rev-parse HEAD
  OUTPUT_VARIABLE actual_revision OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
if(NOT actual_revision STREQUAL expected_revision)
  message(FATAL_ERROR "BoringSSL checkout differs from the approved PoC pin")
endif()
execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${D2FA_BORINGSSL_SOURCE}" status
  --porcelain --untracked-files=all --ignore-submodules=none
  OUTPUT_VARIABLE source_changes OUTPUT_STRIP_TRAILING_WHITESPACE COMMAND_ERROR_IS_FATAL ANY)
if(NOT source_changes STREQUAL "")
  message(FATAL_ERROR "BoringSSL checkout must be clean, including untracked files")
endif()
