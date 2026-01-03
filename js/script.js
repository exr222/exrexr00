document.addEventListener('DOMContentLoaded', () => {
    loadTemplate();
    loadForm();
    setLanguage('en');

    document.getElementById('lang-en').addEventListener('click', () => setLanguage('en'));
    document.getElementById('lang-ar').addEventListener('click', () => setLanguage('ar'));
});

function loadTemplate() {
    fetch('template1.html')
        .then(response => response.text())
        .then(data => {
            document.getElementById('cv-container').innerHTML = data;
        });
}

function loadForm() {
    fetch('form.html')
        .then(response => response.text())
        .then(data => {
            document.getElementById('form-container').innerHTML = data;
            document.getElementById('cv-form').addEventListener('submit', generateCV);
            document.getElementById('download-pdf').addEventListener('click', downloadPDF);
            document.getElementById('add-skill').addEventListener('click', addSkill);
            document.getElementById('add-experience').addEventListener('click', addExperience);
            document.getElementById('add-education').addEventListener('click', addEducation);
        });
}

function generateCV(event) {
    event.preventDefault();

    // Personal Information
    const name = document.getElementById('name').value;
    const title = document.getElementById('title').value;
    const email = document.getElementById('email').value;
    const phone = document.getElementById('phone').value;
    const location = document.getElementById('location').value;

    document.querySelector('.personal-info h2').textContent = name;
    document.querySelector('.personal-info p').textContent = title;
    document.querySelector('.personal-info ul li:nth-child(1)').innerHTML = `<i class="fas fa-envelope"></i> ${email}`;
    document.querySelector('.personal-info ul li:nth-child(2)').innerHTML = `<i class="fas fa-phone"></i> ${phone}`;
    document.querySelector('.personal-info ul li:nth-child(3)').innerHTML = `<i class="fas fa-map-marker-alt"></i> ${location}`;


    // Skills
    const skillsContainer = document.querySelector('.skills ul');
    skillsContainer.innerHTML = ''; // Clear existing skills
    const skills = document.querySelectorAll('#skills-container .skill');
    skills.forEach(skill => {
        const skillName = skill.querySelector('input[type="text"]').value;
        const skillProficiency = skill.querySelector('input[type="number"]').value;
        if (skillName && skillProficiency) {
            const newSkill = document.createElement('li');
            newSkill.innerHTML = `
                <span>${skillName}</span>
                <div class="progress-bar">
                    <div class="progress" style="width: ${skillProficiency}%;"></div>
                </div>
            `;
            skillsContainer.appendChild(newSkill);
        }
    });

    // Work Experience
    const experienceContainer = document.querySelector('.experience');
    // Clear existing experience, but keep the heading
    while (experienceContainer.children.length > 1) {
        experienceContainer.removeChild(experienceContainer.lastChild);
    }
    const experiences = document.querySelectorAll('#experience-container .job');
    experiences.forEach(experience => {
        const jobTitle = experience.querySelector('input[type="text"]:nth-child(1)').value;
        const company = experience.querySelector('input[type="text"]:nth-child(2)').value;
        const dates = experience.querySelector('input[type="text"]:nth-child(3)').value;
        const description = experience.querySelector('textarea').value;
        if (jobTitle && company && dates) {
            const newExperience = document.createElement('div');
            newExperience.className = 'job';
            newExperience.innerHTML = `
                <h4>${jobTitle} at ${company}</h4>
                <p class="date">${dates}</p>
                <ul>
                    <li>${description}</li>
                </ul>
            `;
            experienceContainer.appendChild(newExperience);
        }
    });

    // Education
    const educationContainer = document.querySelector('.education');
    // Clear existing education, but keep the heading
    while (educationContainer.children.length > 1) {
        educationContainer.removeChild(educationContainer.lastChild);
    }
    const educations = document.querySelectorAll('#education-container .degree');
    educations.forEach(education => {
        const degree = education.querySelector('input[type="text"]:nth-child(1)').value;
        const university = education.querySelector('input[type="text"]:nth-child(2)').value;
        const dates = education.querySelector('input[type="text"]:nth-child(3)').value;
        if (degree && university && dates) {
            const newEducation = document.createElement('div');
            newEducation.className = 'degree';
            newEducation.innerHTML = `
                <h4>${degree}</h4>
                <p class="university">${university}</p>
                <p class="date">${dates}</p>
            `;
            educationContainer.appendChild(newEducation);
        }
    });
}

function downloadPDF() {
    const element = document.getElementById('cv-container');
    html2pdf().from(element).save();
}

function addSkill() {
    const container = document.getElementById('skills-container');
    const newSkill = document.createElement('div');
    newSkill.className = 'skill';
    newSkill.innerHTML = `
        <input type="text" placeholder="Skill">
        <input type="number" min="0" max="100" placeholder="Proficiency (%)">
    `;
    container.appendChild(newSkill);
}

function addExperience() {
    const container = document.getElementById('experience-container');
    const newExperience = document.createElement('div');
    newExperience.className = 'job';
    newExperience.innerHTML = `
        <input type="text" placeholder="Job Title">
        <input type="text" placeholder="Company">
        <input type="text" placeholder="Dates">
        <textarea placeholder="Description"></textarea>
    `;
    container.appendChild(newExperience);
}

function addEducation() {
    const container = document.getElementById('education-container');
    const newEducation = document.createElement('div');
    newEducation.className = 'degree';
    newEducation.innerHTML = `
        <input type="text" placeholder="Degree">
        <input type="text" placeholder="University">
        <input type="text" placeholder="Dates">
    `;
    container.appendChild(newEducation);
}

function setLanguage(lang) {
    fetch(`${lang}.json`)
        .then(response => response.json())
        .then(data => {
            document.querySelectorAll('[data-i18n]').forEach(element => {
                const key = element.getAttribute('data-i18n');
                element.innerHTML = data[key];
            });
            if (lang === 'ar') {
                document.documentElement.setAttribute('dir', 'rtl');
            } else {
                document.documentElement.setAttribute('dir', 'ltr');
            }
        });
}
