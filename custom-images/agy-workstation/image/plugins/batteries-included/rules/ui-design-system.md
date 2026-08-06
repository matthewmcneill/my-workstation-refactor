# Rule: UI & Design System Guidelines

1. **Design System Consistency**:
   - Use centralized CSS design tokens (colors, typography, spacing, border-radius) in `index.css` / theme files.
   - Avoid hardcoded ad-hoc hex values inside component styling.

2. **Responsive & Modern Styling**:
   - Ensure mobile-first layouts using CSS Grid and Flexbox.
   - Implement hover, active, and focus states on interactive elements for a dynamic, responsive feel.

3. **Accessibility Integration**:
   - Ensure all custom UI controls have visible focus rings (`:focus-visible`).
   - Validate color contrast ratios (minimum 4.5:1 for standard body text).
