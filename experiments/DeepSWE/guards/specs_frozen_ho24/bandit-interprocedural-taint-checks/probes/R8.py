from lib import *
S = 't = request.args.get("n")\n'
pos = {
 "render_template_string": (S + 'render_template_string("<p>" + t + "</p>")\n', "B624"),
 "render_template_string-var": (S + 'h = f"<p>{t}</p>"\nrender_template_string(h)\n', "B624"),
 "Markup": (S + 'Markup(t)\n', "B624"),
 "markupsafe.Markup": (S + 'markupsafe.Markup("<b>" + t)\n', "B624"),
 "make_response": (S + 'make_response("<p>" + t)\n', "B624"),
 "make_response-var": (S + 'h = f"hi {t}"\nmake_response(h)\n', "B624"),
}
neg = {
 "const-render": ('render_template_string("<p>hi</p>")\n', "B624"),
 "const-make_response": ('make_response("ok")\n', "B624"),
 "Markup-const": ('Markup("<b>hi</b>")\n', "B624"),
}
run_cases(pos, neg)
