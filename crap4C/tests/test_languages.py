from crap4c.languages import functions_in_file

_SOURCE = """
static int *find(const char *key, int n) {
  if (!key || n < 0) return 0;
  for (int i = 0; i < n; i++) {
    if (key[i] == 'x') break;
  }
  switch (n) {
    case 1: return 0;
    default: break;
  }
  while (n--) { do { n++; } while (0); }
  return n > 0 ? &n : 0;
}
int proto(int a);
"""


def test_a_c_function_is_the_message_each_language_answers():
    found = functions_in_file("c", _SOURCE, "src/util/search.c", "/proj")
    assert [fn.name for fn in found] == ["find"]
    assert found[0].language == "c"
    assert found[0].namespace == "util.search"
    assert found[0].start_line == 2
    assert found[0].end_line == 13
    assert found[0].complexity == 10


def test_unknown_language_has_no_functions():
    assert functions_in_file("ruby", "def x\nend\n", "a.rb", "/proj") == []


def test_pointer_declarators_and_prototypes():
    source = "int *find(void) { return 0; }\nint proto(void);\n"
    found = functions_in_file("c", source, "find.c", "/proj")
    assert [(fn.name, fn.complexity) for fn in found] == [("find", 1)]


def test_a_function_returning_a_function_pointer_keeps_its_name():
    source = "int (*signal_handler(int sig))(int) { return 0; }\n"
    assert [fn.name for fn in functions_in_file("c", source, "signal.c", "/proj")] == [
        "signal_handler"
    ]


def test_a_function_pointer_variable_is_not_a_function_unit():
    source = "void (*table[4])(void);\nint (*pick(void))(int) { return 0; }\n"
    assert [fn.name for fn in functions_in_file("c", source, "table.c", "/proj")] == ["pick"]


def test_a_static_inline_definition_in_a_header_is_scored():
    source = """\
#ifndef UTIL_H
#define UTIL_H
static inline int clamp(int x) {
  if (x < 0) {
    return 0;
  }
  return x;
}
int util_prototype(int x);
#endif
"""
    found = functions_in_file("c", source, "include/util.h", "/proj")
    assert [(fn.namespace, fn.name, fn.complexity) for fn in found] == [
        ("include.util", "clamp", 2)
    ]
    assert found[0].start_line == 3
    assert found[0].end_line == 8


def test_comments_and_string_literals_do_not_add_decisions():
    source = """\
/* if (x) for (;;) while (1) case 1: default: ? : && || */
const char *note(void) {
  return "if (x) case 1: ternary ? : and && ||";
}
"""
    found = functions_in_file("c", source, "note.c", "/proj")
    assert found[0].complexity == 1


def test_case_and_default_count_but_switch_else_and_goto_do_not():
    source = """\
int classify(int n) {
  if (n > 0) {
    return 1;
  } else {
    return 0;
  }
  switch (n) {
    case 1: return 2;
    default: return 3;
  }
  goto done;
done:
  return 4;
}
"""
    assert functions_in_file("c", source, "classify.c", "/proj")[0].complexity == 4


def test_logical_operators_without_an_if_add_decisions():
    source = "int both(int a, int b) { return a && b || a; }\n"
    assert functions_in_file("c", source, "both.c", "/proj")[0].complexity == 3


def test_else_if_counts_each_if():
    source = """\
int grade(int x) {
  if (x > 90) return 1;
  else if (x > 80) return 2;
  return 3;
}
"""
    assert functions_in_file("c", source, "grade.c", "/proj")[0].complexity == 3


def test_namespace_is_the_dotted_source_path():
    source = "void run(void) {}\n"
    assert (
        functions_in_file("c", source, "src/app/ui/page.c", "/proj")[0].namespace == "app.ui.page"
    )
    assert functions_in_file("c", source, "page.c", "/proj")[0].namespace == "page"
    assert functions_in_file("c", source, "src\\app\\page.c", "/proj")[0].namespace == "app.page"
    assert functions_in_file("c", source, "./demo/box.c", None)[0].namespace == "demo.box"
    assert (
        functions_in_file("c", source, "/proj/src/app/page.c", "/proj")[0].namespace == "app.page"
    )
    assert functions_in_file("c", source, "app/page.h", "/proj/src")[0].namespace == "app.page"


def test_same_named_statics_in_different_files_stay_distinct():
    source = "static int helper(void) { return 1; }\n"
    first = functions_in_file("c", source, "src/a/one.c", "/proj")[0]
    second = functions_in_file("c", source, "src/b/two.c", "/proj")[0]
    assert first.name == second.name == "helper"
    assert (first.namespace, second.namespace) == ("a.one", "b.two")


def test_the_byte_span_covers_the_whole_definition():
    source = "static inline int clamp(int x) {\n  return x;\n}\n"
    found = functions_in_file("c", source, "clamp.h", "/proj")[0]
    assert source[found.start_byte : found.end_byte] == source.rstrip("\n")
    assert found.start_byte == 0


def test_nested_control_flow_in_a_loop_body_is_counted():
    source = """\
int scan(int *xs, int n) {
  int found = 0;
  for (int i = 0; i < n; i++) {
    while (xs[i] > 0) {
      if (xs[i] % 2 == 0) {
        found++;
      }
      xs[i]--;
    }
  }
  return found;
}
"""
    assert functions_in_file("c", source, "scan.c", "/proj")[0].complexity == 4


def test_an_empty_source_has_no_functions():
    assert functions_in_file("c", "", "empty.c", "/proj") == []


def test_a_deep_expression_does_not_recurse_off_the_stack():
    expression = " + ".join(["1"] * 1200)
    source = f"int huge(void) {{\n  return {expression};\n}}\n"
    found = functions_in_file("c", source, "huge.c", "/proj")
    assert [(fn.name, fn.complexity) for fn in found] == [("huge", 1)]
