frappe.pages['agriculture-docs'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Dokumentasi Agriculture Management',
		single_column: true,
	});
	$(page.body).html(frappe.render_template('agriculture_docs', {}));
};