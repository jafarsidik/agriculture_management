frappe.pages['agriculture-docs'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Dokumentasi Agriculture Management',
		single_column: true,
	});
	$(page.body).html(frappe.render_template('agriculture_docs', {}));

	const body = page.body;
	const links = Array.from(body.querySelectorAll('.docs-nav a[data-target]'));

	function setActive(id) {
		links.forEach((link) => link.classList.toggle('active', link.dataset.target === id));
	}

	links.forEach((link) => {
		link.addEventListener('click', (event) => {
			event.preventDefault();
			const target = body.querySelector('#' + link.dataset.target);
			if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
			setActive(link.dataset.target);
		});
	});

	const headings = Array.from(body.querySelectorAll('.docs-content h2[id]'));
	if (headings.length) {
		setActive(headings[0].id);
		if ('IntersectionObserver' in window) {
			const observer = new IntersectionObserver(
				(entries) => {
					const visible = entries
						.filter((entry) => entry.isIntersecting)
						.sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
					if (visible.length) setActive(visible[0].target.id);
				},
				{ root: null, rootMargin: '-15% 0px -70% 0px', threshold: 0 },
			);
			headings.forEach((heading) => observer.observe(heading));
		}
	}
};