# Project Rules & Constraints

## Project Information
- **Website Name:** BookNJoy
- **Project Type:** Cricket Turf Booking Website
- **Description:** BookNJoy is a web application for booking cricket turfs, allowing users to reserve and manage turf bookings online.

## Technology Stack
This project **MUST ONLY** use the following technologies:

1. **HTMX** - For dynamic HTML interactions
2. **AlpineJS** - For JavaScript functionality
3. **Tailwind CSS** - For styling
4. **Django** - Backend framework

## Fonts
**ONLY** use these two Google Fonts:

### Font 1: Noto Sans
```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans:ital,wght@0,100..900;1,100..900&display=swap" rel="stylesheet">
```

### Font 2: Momo Trust Display
```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Momo+Trust+Display&family=Noto+Sans:ital,wght@0,100..900;1,100..900&display=swap" rel="stylesheet">
```

## Icons
**ONLY** use icons from Google Fonts (Material Icons or Material Symbols).

## Global Notification System

### Overview
This is the **standard notification design** for the entire project. All notifications throughout the application **MUST** use this same design system. Only the notification color, text, and icon may change based on the situation (success, error, warning, info).

### Animation Requirements
**IMPORTANT**: All notifications **MUST** always appear with a smooth entrance animation. The notification should slide in from the right with a soft, smooth transition. Never display notifications without the entrance animation - always trigger the animation via JavaScript after the element is added to the DOM.

### Notification Container HTML
Add this container to your template (typically in the content block, near the top):

```html
<!-- Notification Container -->
<div class="notification-container" id="notificationContainer"></div>
```

### CSS Styles
Add these styles to your template's `{% block extra_head %}` section:

```css
/* Notification Styles */
.notification-container {
    position: fixed;
    top: 4.5rem; /* Below navbar on mobile (h-14 = 3.5rem + 1rem spacing) */
    right: 1rem;
    z-index: 9999;
    max-width: 90%;
    width: 100%;
    max-width: 400px;
}

@media (min-width: 768px) {
    .notification-container {
        top: 5rem; /* Below navbar on desktop (h-16 = 4rem + 1rem spacing) */
    }
}

.notification {
    background: white;
    border-radius: 0.75rem;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
    padding: 1rem 1.25rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    border-left: 4px solid #ef4444; /* Default: red for errors */
    opacity: 0;
    transform: translateX(100%);
    transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94); /* Smooth, soft entrance animation */
}

.notification.show {
    opacity: 1;
    transform: translateX(0);
}

.notification.fade-out {
    opacity: 0;
    transform: translateX(100%);
}

.notification-icon {
    flex-shrink: 0;
    width: 1.5rem;
    height: 1.5rem;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #fef2f2; /* Default: light red background */
    border-radius: 50%;
    color: #ef4444; /* Default: red icon */
}

.notification-icon .material-icons {
    font-size: 1.125rem;
}

.notification-message {
    flex: 1;
    font-size: 0.875rem;
    line-height: 1.5;
    color: #1f2937;
    font-weight: 500;
}

@media (max-width: 640px) {
    .notification-container {
        top: 4.5rem; /* Below navbar on mobile (h-14 = 3.5rem + 1rem spacing) */
        right: 0.75rem;
        left: 0.75rem;
        max-width: 100%;
    }
    
    .notification {
        padding: 0.875rem 1rem;
    }
    
    .notification-message {
        font-size: 0.8125rem;
    }
}
```

### JavaScript Function
Add this JavaScript function to your template's `{% block extra_scripts %}` section:

```javascript
function showNotification(message, type = 'error') {
    const notificationContainer = document.getElementById('notificationContainer');
    
    // Remove any existing notifications
    notificationContainer.innerHTML = '';
    
    // Define notification styles based on type
    const notificationStyles = {
        'success': {
            borderColor: '#10b981',
            iconBg: '#d1fae5',
            iconColor: '#10b981',
            icon: 'check_circle'
        },
        'error': {
            borderColor: '#ef4444',
            iconBg: '#fef2f2',
            iconColor: '#ef4444',
            icon: 'error'
        },
        'warning': {
            borderColor: '#f59e0b',
            iconBg: '#fef3c7',
            iconColor: '#f59e0b',
            icon: 'warning'
        },
        'info': {
            borderColor: '#3b82f6',
            iconBg: '#dbeafe',
            iconColor: '#3b82f6',
            icon: 'info'
        }
    };
    
    const style = notificationStyles[type] || notificationStyles['error'];
    
    // Create notification element
    const notification = document.createElement('div');
    notification.className = 'notification';
    notification.style.borderLeftColor = style.borderColor;
    notification.innerHTML = `
        <div class="notification-icon" style="background: ${style.iconBg}; color: ${style.iconColor};">
            <span class="material-icons">${style.icon}</span>
        </div>
        <div class="notification-message">${message}</div>
    `;
    
    // Append to container
    notificationContainer.appendChild(notification);
    
    // CRITICAL: Always trigger smooth entrance animation after element is added to DOM
    // Use requestAnimationFrame for smooth animation timing
    requestAnimationFrame(() => {
        requestAnimationFrame(() => {
            notification.classList.add('show');
        });
    });
    
    // Auto-hide after 3 seconds with fade-out
    setTimeout(() => {
        notification.classList.add('fade-out');
        setTimeout(() => {
            notification.remove();
        }, 400); // Match transition duration (0.4s)
    }, 3000);
}
```

### Usage Examples

```javascript
// Success notification (green)
showNotification('Your booking was successful!', 'success');

// Error notification (red) - default
showNotification('Please first sign up with your email.');

// Warning notification (orange)
showNotification('Your session will expire soon.', 'warning');

// Info notification (blue)
showNotification('New features are available!', 'info');
```

### Notification Types

1. **Success** (`'success'`)
   - Color: Green (#10b981)
   - Icon: `check_circle`
   - Use for: Successful operations, confirmations

2. **Error** (`'error'`) - Default
   - Color: Red (#ef4444)
   - Icon: `error`
   - Use for: Errors, failures, validation issues

3. **Warning** (`'warning'`)
   - Color: Orange (#f59e0b)
   - Icon: `warning`
   - Use for: Warnings, cautions

4. **Info** (`'info'`)
   - Color: Blue (#3b82f6)
   - Icon: `info`
   - Use for: Informational messages

### Design Principles

- **Position**: Fixed below navbar, top-right corner
  - **Mobile**: `top: 4.5rem` (72px) - 1rem spacing below navbar (navbar height: h-14 = 3.5rem)
  - **Desktop**: `top: 5rem` (80px) - 1rem spacing below navbar (navbar height: h-16 = 4rem)
  - **Right Position**: `right: 1rem` on desktop, `right: 0.75rem` on mobile
  - **IMPORTANT**: Notifications **MUST** appear below the navbar, not at the very top of the screen
- **Responsive**: Adapts to mobile screens (full width on small screens)
- **Animation**: **MUST** always use smooth, soft entrance animation - slide-in from right with 0.4s transition using cubic-bezier(0.25, 0.46, 0.45, 0.94) easing, fade-out after 3 seconds
- **Auto-dismiss**: Automatically disappears after 3 seconds
- **Consistent**: Same design across all pages
- **Accessible**: High contrast, clear icons, readable text
- **Animation Timing**: Always use `requestAnimationFrame` (double-buffered) to trigger entrance animation after DOM insertion

### Important Rules

- **ALWAYS** use this notification system for all notifications in the project
- **DO NOT** create custom notification designs
- **ONLY** modify: color (via type parameter), text (message), and icon (via type parameter)
- **DO NOT** change: position, animation, timing, container structure, or base styling
- **CRITICAL**: Never display notifications without the smooth entrance animation - always use `requestAnimationFrame` to trigger animation after DOM insertion
- **CRITICAL**: Never add the `show` class directly in HTML - always add it via JavaScript after the element is in the DOM
- The notification container should be added to templates that need notifications

## Important Notes
- Do not use any other CSS frameworks (Bootstrap, Bulma, etc.)
- Do not use any other JavaScript frameworks (React, Vue, etc.)
- Do not use any other icon libraries (Font Awesome, Heroicons, etc.)
- Stick strictly to the approved technology stack

---

## Role-Based Access Control System

### Overview
The application uses a three-tier role-based system: **User**, **Owner**, and **Admin**. All users start as regular Users and can upgrade to Owner status. Admins are created separately with special credentials.

### Roles

#### 1. User (Default Role)
- **Initial Role**: Everyone signs up as a User
- **Access**: Basic user features, browsing, booking turfs
- **Upgrade Path**: Can upgrade to Owner from within user dashboard
- **URL Path**: `/user/*`

#### 2. Owner
- **Upgrade From**: User role (upgrade available in user dashboard)
- **Access**: Manage turfs, view bookings, business operations
- **Verification**: Requires admin verification after upgrade
- **URL Path**: `/owner/*`

#### 3. Admin
- **Creation**: Created separately with special admin email/password
- **Access**: Full system access, user/owner management, verification
- **Login**: Uses same sign-in page but with special admin email format
- **URL Path**: `/admin/*` (Note: `/admin/` is Django admin, use `/admin-panel/` for custom admin)

### Authentication Workflow

#### Signup Process
1. All new users sign up through `/sign-up/` page
2. Everyone is created with `role='user'` by default
3. User profile is automatically created
4. After signup, user is redirected to `/user/dashboard/`

#### Login Process
1. **Users & Owners**: Login through `/sign-in/` page with username/email and password
2. **Admins**: Login through same `/sign-in/` page but must use special admin email format:
   - Admin emails must end with `@booknjoy.admin` domain
   - Or use predefined admin emails from `ADMIN_LOGIN_EMAILS` setting
3. After login, users are redirected based on role:
   - Users → `/user/dashboard/`
   - Owners → `/owner/dashboard/`
   - Admins → `/admin-panel/dashboard/`

#### Role Upgrade Process (User → Owner)
1. User logs in and accesses `/user/dashboard/`
2. User clicks "Upgrade to Owner" button
3. User fills out owner registration form with business details
4. System creates `Owner` profile linked to user
5. User's role is updated to `role='owner'` and `is_active_owner=True`
6. Owner status requires admin verification (`is_verified=False` initially)
7. After upgrade, user is redirected to `/owner/dashboard/`

#### Owner Approval and Default Turf/Unit Creation
**IMPORTANT RULE**: When an owner is approved by an admin and their account is created:
1. A default `Turf` is automatically created for the owner using the turf name from the owner request
2. This first turf from the owner form is marked with `is_default=True` and cannot be deleted
3. A default `Unit` named "Unit 1" is automatically created for that turf
4. The default unit is marked with `is_default=True`
5. Each owner must have exactly one default turf and one default unit at all times
6. The default turf and unit are created with the same location details from the owner request
7. The default turf always appears first in the "Your Turfs" section
8. Only non-default turfs can be deleted by the owner

### Folder Structure

```
project_root/
├── users/              # User app - base authentication
│   ├── models.py       # User model, UserProfile model
│   ├── views.py        # User views (signup, login, dashboard)
│   ├── urls.py         # User URL routing (/user/*)
│   └── middleware.py   # Role-based access middleware
│
├── owners/             # Owner app - owner-specific features
│   ├── models.py       # Owner model, OwnerBankDetails model
│   ├── views.py        # Owner views (dashboard, upgrade)
│   └── urls.py         # Owner URL routing (/owner/*)
│
├── admins/             # Admin app - admin-specific features
│   ├── models.py       # AdminProfile model, AdminActivityLog model
│   ├── views.py        # Admin views (dashboard, management)
│   └── urls.py         # Admin URL routing (/admin-panel/*)
│
└── templates/
    ├── users/          # User-specific templates
    ├── owners/         # Owner-specific templates
    └── admins/         # Admin-specific templates
```

### URL Structure

#### Public URLs
- `/` - Home page
- `/sign-in/` - Login page (for all roles)
- `/sign-up/` - Signup page (creates User role)

#### Role-Based URLs
- `/user/*` - User dashboard and features
- `/owner/*` - Owner dashboard and features
- `/admin-panel/*` - Admin dashboard and features (Note: `/admin/` is Django admin)

### Database Structure

#### Data Separation Strategy
To prevent data collisions, each role has separate tables:

1. **Users Table** (`users_user`)
   - Base authentication table
   - Contains: username, email, password, role, full_name, phone
   - All users (User, Owner, Admin) are stored here
   - Role field determines access level

2. **User Profiles Table** (`users_userprofile`)
   - Extended user information
   - One-to-one with User
   - Contains: avatar, bio, address, preferences
   - Only for regular users

3. **Owners Table** (`owners_owner`)
   - Owner-specific business data
   - One-to-one with User (only for role='owner' or 'admin')
   - Contains: business_name, business_address, verification status
   - Separate from user data to prevent collisions

4. **Owner Bank Details Table** (`owners_ownerbankdetails`)
   - Financial information for owners
   - One-to-one with Owner
   - Keeps financial data isolated

5. **Admin Profiles Table** (`admins_adminprofile`)
   - Admin-specific data
   - One-to-one with User (only for role='admin')
   - Contains: employee_id, permissions, activity tracking
   - Separate from user/owner data

6. **Admin Activity Logs Table** (`admins_adminactivitylog`)
   - Audit trail for admin actions
   - Tracks all admin operations
   - Separate table for performance

#### Database Optimization
- All foreign keys are indexed for fast joins
- Role field is indexed for quick role-based queries
- Created_at fields are indexed for time-based queries
- Composite indexes on frequently queried field combinations
- Separate tables prevent data collisions and improve query performance

### Performance Optimizations

#### Database
- Strategic indexes on role, email, username, created_at fields
- Composite indexes for common query patterns
- Separate tables reduce table size and improve query speed
- Foreign key indexes for fast joins

#### Caching
- Template caching in production (disabled in DEBUG mode)
- Session caching for authenticated users
- Query result caching for frequently accessed data

#### Code Organization
- Modular app structure (users, owners, admins)
- Separate models prevent data collisions
- Role-based middleware for efficient access control
- Lazy loading of related objects where appropriate

### Security Considerations

1. **Role Verification**: Middleware checks user role before allowing access to role-specific URLs
2. **Admin Login**: Special email format required for admin authentication
3. **Data Isolation**: Separate tables ensure data from different roles never collide
4. **Activity Logging**: All admin actions are logged for audit purposes
5. **Verification System**: Owner accounts require admin verification before full activation

### Middleware Configuration

#### Role-Based Access Control Middleware

**Location**: `users/middleware.py`

**Purpose**: Enforces role-based access control for role-specific URLs. Ensures users can only access URLs that match their role.

**Middleware Class**: `RoleBasedAccessMiddleware`

**Configuration in `config/settings.py`**:
```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'users.middleware.RoleBasedAccessMiddleware',  # ⚠️ MUST be after AuthenticationMiddleware
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
]
```

**CRITICAL**: The `RoleBasedAccessMiddleware` **MUST** be placed **AFTER** `AuthenticationMiddleware` in the MIDDLEWARE list. This ensures that `request.user` is available when the middleware runs.

#### Middleware Behavior

**Public URLs** (No role checking required):
- `/` - Home page
- `/sign-in/` - Login page
- `/sign-up/` - Signup page
- `/about/`, `/blog/`, `/service/`, `/contact/` - Public pages
- `/partial/*` - HTMX partial endpoints
- `/admin/` - Django admin (handled separately)
- `/static/*`, `/media/*` - Static/media files

**Role-Specific URL Access Rules**:
- `/user/*` - **Only accessible by** users with `role='user'`
- `/owner/*` - **Only accessible by** users with `role='owner'` or `role='admin'`
- `/admin-panel/*` - **Only accessible by** users with `role='admin'`

#### Access Control Flow

1. **Unauthenticated User** accessing role-specific URL:
   - Redirected to `/sign-in/` with `?next=<original_url>` parameter
   - User can login and will be redirected back to original URL

2. **Authenticated User** with wrong role:
   - Redirected to their role's dashboard:
     - `role='user'` → `/user/`
     - `role='owner'` → `/owner/`
     - `role='admin'` → `/admin-panel/`
   - Warning logged for security monitoring

3. **Authenticated User** with correct role:
   - Access granted, request continues normally

#### Logging

The middleware logs:
- **Warning**: Unauthenticated access attempts to role-specific URLs
- **Warning**: Authenticated users attempting to access URLs for different roles
- **Debug**: Successful access grants (when DEBUG=True)

#### Adding New Role-Specific URLs

When adding new role-specific URL patterns:

1. **Update `ROLE_URL_MAPPING`** in `users/middleware.py`:
```python
ROLE_URL_MAPPING = {
    '/user/': ['user'],
    '/owner/': ['owner', 'admin'],
    '/admin-panel/': ['admin'],
    '/new-role-url/': ['role1', 'role2'],  # Add new mapping
}
```

2. **Update `_get_redirect_url_for_role`** method if needed for custom redirects

3. **Test** access control with different user roles

#### Important Notes

- **Order Matters**: Middleware order in `MIDDLEWARE` list is critical
- **Public URLs**: Always add new public URLs to `PUBLIC_URLS` list if they should be accessible without authentication
- **HTMX Requests**: Middleware respects HTMX requests and handles redirects appropriately
- **Performance**: Middleware is lightweight and only processes role-specific URLs

### Workflow Summary

1. **New User Signup** → Creates User with `role='user'` → Redirects to `/user/dashboard/`
2. **User Login** → Authenticates → Redirects to `/user/dashboard/` (or `/owner/dashboard/` if upgraded)
3. **User Upgrades to Owner** → Fills business form → Creates Owner profile → Updates role → Redirects to `/owner/dashboard/`
4. **Admin Login** → Uses special email → Authenticates → Redirects to `/admin-panel/dashboard/`
5. **Owner Verification** → Admin verifies owner → Sets `is_verified=True` → Owner can fully operate

---

## Role-Based and Authentication-Based Feature Synchronization

### Overview
**CRITICAL RULE**: All features, UI elements, navigation buttons, and functionality **MUST** be deeply synchronized based on:
1. **User Authentication Status** (logged in vs. not logged in)
2. **User Role** (user, owner, admin)
3. **View Type** (desktop vs. mobile)

### Core Synchronization Principles

#### 1. Authentication-Based Synchronization
**Rule**: When a user is logged in, ALL pages (Home, About, Blog, Services, Contact, etc.) **MUST** show:
- User button dropdown (instead of Login/Signup button) in desktop navbar
- User button (instead of Login/Signup button) in mobile side panel
- User menu items (My Bookings, Logout, etc.) in both desktop dropdown and mobile panel
- Same user information (name, role display) across all pages

**Implementation**:
- Use `{% if user.is_authenticated %}` condition (NOT `{% if is_user_page and user.is_authenticated %}`)
- User button **MUST** appear on ALL pages when logged in, not just role-specific pages
- Login/Signup button **MUST** only appear when `{% if not user.is_authenticated %}`

#### 2. Role-Based Feature Synchronization
**Rule**: All features **MUST** be synchronized deeply according to user role:

**For All Roles (User, Owner, Admin)**:
- Navigation buttons (Home, About, Blog, Services, Contact) **MUST** be identical
- Icons for navigation buttons **MUST** match exactly between desktop and mobile
- User button design and layout **MUST** be identical across all pages
- User menu items (My Bookings, Logout, etc.) **MUST** appear in same order in both desktop and mobile

**For Specific Roles**:
- **User Role**: Shows "Player" as role text, has access to user-specific features
- **Owner Role**: Should show "Owner" as role text (when implemented), has access to owner-specific features
- **Admin Role**: Should show "Admin" as role text (when implemented), has access to admin-specific features
- Role-specific menu items **MUST** be added to both desktop dropdown AND mobile panel simultaneously

#### 3. Desktop-Mobile Synchronization
**Rule**: Desktop navbar and mobile side panel **MUST** stay fully synchronized:

**Navigation Buttons**:
- Same buttons in same order
- Same icons for each button
- Same href/URLs
- Same text labels
- When adding/removing/renaming a button, **MUST** update both desktop and mobile

#### 4. Footer Navigation Links Synchronization
**Rule**: Footer navigation links **MUST** be synchronized with navbar/navpanel navigation links:

**CRITICAL**: Footer navlinks **MUST** match navbar/navpanel nav links (excluding user dropdown buttons):
- Same navigation buttons in same order as navbar
- Same href/URLs for each link
- Same text labels (in uppercase for footer)
- When adding/removing/renaming a button in navbar, **MUST** also update footer navlinks
- Footer navlinks should include: Home, About, Blog, Turfs, Services, Contact (matching navbar order)
- User dropdown menu items (My Bookings, Logout, etc.) are **NOT** included in footer navlinks

#### 5. Duplicate Component Synchronization
**Rule**: When components are duplicated across multiple templates, they **MUST** always be kept fully synchronized:

**CRITICAL**: If any component (navbar, footer, menu, button, etc.) is duplicated in multiple templates:
- **ORIGINAL COMPONENT**: One template serves as the "source of truth" (e.g., `templates/core/index.html` for navbar)
- **DUPLICATE COMPONENTS**: All duplicates **MUST** be kept identical to the original
- **SYNCHRONIZATION REQUIREMENTS**:
  - Same HTML structure and classes
  - Same Alpine.js handlers and data bindings
  - Same href/URLs and navigation logic
  - Same icons, text, and styling
  - Same user authentication checks
  - Same responsive behavior

**When Updating Duplicated Components**:
1. **Identify Original**: Determine which template contains the original component
2. **Update Original First**: Make changes to the original component
3. **Update All Duplicates**: Immediately update ALL duplicate instances to match exactly
4. **Add Synchronization Comments**: Include comments in duplicates indicating:
   - That it's a duplicate
   - Location of the original component
   - Warning to keep synchronized

**Example Synchronization Comment**:
```django
<!-- ====================================================================
     NAVBAR - DUPLICATED FROM templates/core/index.html
     ⚠️ CRITICAL SYNCHRONIZATION RULE: This navbar is a DUPLICATE
     ⚠️ When making ANY changes to the navbar in index.html, you MUST also update this navbar to match exactly
     ⚠️ ORIGINAL LOCATION: templates/core/index.html (lines 88-439)
     ⚠️ Keep this duplicate fully synchronized with the original at all times
     ==================================================================== -->
```

**Known Duplicated Components**:
- **Navbar**: Duplicated in `templates/core/owner_forms.html` (original: `templates/core/index.html`)
- **Footer**: Included via template include, automatically synced (no action needed)
- **Mobile Menu**: Duplicated in `templates/core/owner_forms.html` (original: `templates/core/index.html`)

**Best Practice**: Whenever possible, use Django template includes (`{% include %}`) instead of duplicating code to avoid synchronization issues.

**User Menu Items**:
- Same items in same order
- Same icons for each item
- Same functionality (links, forms, actions)
- Same styling (except mobile uses `mobile-nav-button` class)
- When adding/removing/renaming a menu item, **MUST** update both desktop dropdown and mobile panel

**User Button**:
- Same design and layout
- Same user information display (name, role)
- Same icons
- Same dropdown functionality (desktop) / same button list (mobile)

### Implementation Rules

#### Template Conditions
```django
{# CORRECT: Show user button on all pages when logged in #}
{% if user.is_authenticated %}
    {# User button and menu items #}
{% else %}
    {# Login/Signup button #}
{% endif %}

{# INCORRECT: Only showing on specific page #}
{% if is_user_page and user.is_authenticated %}
    {# This is WRONG - user button should appear on all pages #}
{% endif %}
```

#### Code Comments Requirement
**MANDATORY**: All navigation and user menu sections **MUST** include synchronization comments:
```django
<!-- ⚠️ SYNCHRONIZATION RULE: Always keep mobile nav and desktop nav fully synchronized. -->
<!-- ⚠️ Always keep desktop navbar and mobile nav panel fully synced in buttons, icons, and design. -->
```

#### Adding New Features
When adding any new feature that appears in navigation or user menus:

1. **Check Authentication Status**: Determine if feature should appear for:
   - All authenticated users
   - Specific roles only (user, owner, admin)
   - All users (including unauthenticated)

2. **Update Desktop View**: Add feature to desktop navbar/dropdown

3. **Update Mobile View**: Add same feature to mobile side panel

4. **Maintain Order**: Keep same order in both desktop and mobile

5. **Match Icons**: Use same icon in both views

6. **Match Functionality**: Ensure same action/behavior in both views

7. **Add Comments**: Include synchronization comments in code

8. **Test Both Views**: Verify feature works identically in desktop and mobile

### Synchronization Checklist

When modifying navigation or user features, **ALWAYS** verify:

- [ ] Desktop navbar updated
- [ ] Mobile side panel updated
- [ ] Same buttons/items in same order
- [ ] Same icons used
- [ ] Same URLs/hrefs
- [ ] Same text labels
- [ ] Same functionality
- [ ] Authentication conditions match
- [ ] Role conditions match (if role-specific)
- [ ] Synchronization comments added
- [ ] Tested on both desktop and mobile views

### Deep Synchronization Requirements

#### UI Elements
- **Buttons**: Same design, size, spacing, colors
- **Icons**: Same icon library, same size, same positioning
- **Text**: Same font, same size, same labels
- **Spacing**: Consistent spacing between elements
- **Colors**: Same color scheme (except role-specific styling like red logout button)

#### Functionality
- **Actions**: Same behavior when clicked
- **Forms**: Same form structure and submission
- **Navigation**: Same redirect behavior
- **State Management**: Same state handling (dropdowns, menus, etc.)

#### Data Display
- **User Information**: Same user data displayed (name, role, etc.)
- **Menu Items**: Same items available
- **Access Control**: Same access rules applied

### Role-Specific Synchronization

#### User Role Features
- User button shows "Player" role text
- My Bookings menu item
- Logout menu item
- Access to `/user/*` URLs

#### Owner Role Features (When Implemented)
- User button should show "Owner" role text
- Owner-specific menu items (e.g., "My Turfs", "My Bookings", "Analytics")
- Logout menu item
- Access to `/owner/*` URLs
- **MUST** sync all owner features between desktop and mobile

#### Admin Role Features (When Implemented)
- User button should show "Admin" role text
- Admin-specific menu items (e.g., "Dashboard", "User Management", "Owner Verification")
- Logout menu item
- Access to `/admin-panel/*` URLs
- **MUST** sync all admin features between desktop and mobile

---

## Control Panel System Rules (Admin & Owner)

### Overview
The Control Panel is a sidebar navigation system for Admin and Owner roles. When a control panel button is clicked, it opens a dedicated page on the right side of the control panel (below the navbar).

### Core Rules

#### 1. Control Panel Page Creation
**CRITICAL RULE**: When adding a new button to the control panel that requires a page to open:

1. **Page Location**: The page **MUST** be created as an independent page that opens on the right side of the control panel, positioned below the navbar
2. **Page Structure**: Each control panel page **MUST** be a separate, independent template file
3. **No Duplicates**: **NEVER** create duplicate pages - always check if a page already exists before creating a new one
4. **Responsive Design**: Every control panel page **MUST** be fully responsive for both desktop and mobile views

#### 2. Page Positioning and Layout

**Desktop View (PC)**:
- Control panel pages open on the right side of the control panel sidebar
- Pages are positioned using: `fixed left-0 md:left-64 lg:left-72` (when panel is open)
- When control panel is closed, pages **MUST** expand to full width: `md:left-0`
- Pages use smooth transitions: `transition-all duration-300 ease-in-out`
- Pages are positioned below navbar: `top-14 md:top-16`

**Mobile View**:
- Control panel overlays the page (full width overlay)
- Control panel pages take full width of screen: `left-0`
- Pages are positioned below navbar: `top-14`

#### 3. Control Panel State Management

**PC View Only - Navigation Behavior**:
- When navigating between control panel pages by clicking control panel buttons, the control panel **MUST** stay open
- The control panel **ONLY** closes when the close button is explicitly clicked
- Panel state is preserved using `sessionStorage` during navigation
- When control panel closes, the currently opened control panel page **MUST** expand to full screen width

**Implementation Requirements**:
- Use Alpine.js `x-data` for state management
- Store panel state in `sessionStorage` for persistence across page reloads
- Use `:class` binding for dynamic positioning based on panel state
- Add comments explaining PC view behavior

#### 4. Page Template Structure

**Required Template Pattern**:
```django
<!-- Control Panel Page Template -->
{% load static %}
{% csrf_token %}
<div class="min-h-full bg-gray-50">
    <!-- Page Content -->
    <div class="h-full px-3 sm:px-4 lg:px-6 py-3 sm:py-4">
        <!-- Page Header -->
        <!-- Page Body -->
    </div>
</div>
```

**Required View Pattern**:
```python
# views.py
@login_required
@never_cache
def admin_page_name(request):
    """Admin page description"""
    return render(request, 'core/index.html', {
        'current_page': 'page-name',
        'is_admin_page': True,
        'user': request.user,
        # Add page-specific context
    })
```

**Required URL Pattern**:
```python
# urls.py
path('page-name/', views.admin_page_name, name='admin_page_name'),
```

**Required Template Inclusion**:
```django
<!-- In templates/core/index.html -->
{% if is_admin_page and current_page == 'page-name' %}
<div 
    :class="controlPanelOpen ? 'md:left-64 lg:left-72' : 'md:left-0'"
    class="page-name-container fixed left-0 top-14 md:top-16 right-0 h-[calc(100vh-3.5rem)] md:h-[calc(100vh-4rem)] bg-gray-50 overflow-y-auto z-20 md:z-30 transition-all duration-300 ease-in-out" 
    style="scrollbar-width: thin; scrollbar-color: #cbd5e1 #f1f5f9;">
    {% include 'admins/page_name_page.html' %}
</div>
{% endif %}
```

#### 5. Control Panel Button Implementation

**Required Button Pattern**:
```django
<!-- In Control Panel Sidebar -->
<!-- PC VIEW: Control panel stays open when navigating between control panel pages -->
<!-- The panel state is preserved via sessionStorage during navigation -->
<a href="/admin/page-name/" 
   @click="sessionStorage.setItem('controlPanelOpen', 'true'); sessionStorage.setItem('userClosedPanel', 'false');" 
   class="w-full nav-button flex items-center gap-1.5 justify-start">
    <span class="material-icons text-sm">icon_name</span>
    <span>Page Name</span>
</a>
```

#### 6. Responsive Design Requirements

**Mobile View**:
- Control panel overlays the page (z-index: z-50)
- Pages use full screen width
- All content must be readable and accessible on mobile
- Touch-friendly button sizes and spacing

**Desktop View**:
- Pages adjust width based on control panel state
- Smooth transitions when panel opens/closes
- Proper spacing and layout for larger screens

#### 7. Scrollbar Management

**Requirements**:
- Each control panel page container **MUST** have its own scrollbar
- Use custom scrollbar styling for consistency
- Scrollbar should be thin and subtle
- No duplicate scrollbars - only one scrollbar per page container

**Scrollbar Styling**:
```css
.page-name-container::-webkit-scrollbar {
    width: 8px;
}
.page-name-container::-webkit-scrollbar-track {
    background: #f1f5f9;
}
.page-name-container::-webkit-scrollbar-thumb {
    background: #cbd5e1;
    border-radius: 4px;
}
.page-name-container::-webkit-scrollbar-thumb:hover {
    background: #94a3b8;
}
```

#### 8. Error Prevention Checklist

**Before Creating a New Control Panel Page**:
- [ ] Check if page already exists (no duplicates)
- [ ] Verify page name is unique and descriptive
- [ ] Create view function with proper decorators
- [ ] Add URL route with correct name
- [ ] Create template file in `templates/admins/`
- [ ] Add template inclusion in `templates/core/index.html`
- [ ] Add control panel button with proper click handler
- [ ] Add page to `pageMap` in Alpine.js `x-init`
- [ ] Add page to control panel pages array in navigation logic
- [ ] Test responsive design on mobile and desktop
- [ ] Verify panel stays open during navigation (PC view)
- [ ] Verify panel closes only via close button
- [ ] Verify page expands to full width when panel closes
- [ ] Add custom scrollbar styling
- [ ] Test smooth transitions

**DO NOT**:
- ❌ Create duplicate pages
- ❌ Skip responsive design
- ❌ Forget to add page to navigation logic
- ❌ Skip sessionStorage for panel state
- ❌ Create pages without proper view decorators
- ❌ Skip scrollbar styling
- ❌ Forget to add smooth transitions

**ALWAYS**:
- ✅ Check for existing pages before creating new ones
- ✅ Make pages fully responsive
- ✅ Add proper comments explaining PC view behavior
- ✅ Use sessionStorage for state persistence
- ✅ Add smooth transitions
- ✅ Test on both mobile and desktop
- ✅ Follow the template structure pattern
- ✅ Use consistent naming conventions

### Control Panel Implementation Example

**Complete Implementation Flow**:

1. **Add View** (`admins/views.py`):
```python
@login_required
@never_cache
def admin_new_page(request):
    """New control panel page"""
    return render(request, 'core/index.html', {
        'current_page': 'new-page',
        'is_admin_page': True,
        'user': request.user,
    })
```

2. **Add URL** (`admins/urls.py`):
```python
path('new-page/', views.admin_new_page, name='admin_new_page'),
```

3. **Create Template** (`templates/admins/new_page_page.html`):
```django
{% load static %}
{% csrf_token %}
<div class="min-h-full bg-gray-50">
    <div class="h-full px-3 sm:px-4 lg:px-6 py-3 sm:py-4">
        <!-- Page content -->
    </div>
</div>
```

4. **Add to index.html** (`templates/core/index.html`):
```django
{% if is_admin_page and current_page == 'new-page' %}
<div 
    :class="controlPanelOpen ? 'md:left-64 lg:left-72' : 'md:left-0'"
    class="new-page-container fixed left-0 top-14 md:top-16 right-0 h-[calc(100vh-3.5rem)] md:h-[calc(100vh-4rem)] bg-gray-50 overflow-y-auto z-20 md:z-30 transition-all duration-300 ease-in-out" 
    style="scrollbar-width: thin; scrollbar-color: #cbd5e1 #f1f5f9;">
    {% include 'admins/new_page_page.html' %}
</div>
{% endif %}
```

5. **Add Button** (in Control Panel Sidebar):
```django
<a href="/admin/new-page/" 
   @click="sessionStorage.setItem('controlPanelOpen', 'true'); sessionStorage.setItem('userClosedPanel', 'false');" 
   class="w-full nav-button flex items-center gap-1.5 justify-start">
    <span class="material-icons text-sm">icon</span>
    <span>New Page</span>
</a>
```

6. **Update Alpine.js** (add to `pageMap` and control panel pages array)

### Error Prevention

**DO NOT**:
- Add features to desktop without adding to mobile
- Add features to mobile without adding to desktop
- Use different icons for same feature in desktop vs. mobile
- Use different text labels for same feature
- Show user button only on specific pages (must show on all pages when logged in)
- Show Login/Signup button when user is logged in
- Use `is_user_page` condition for user button (use `user.is_authenticated` instead)

**ALWAYS**:
- Update both desktop and mobile simultaneously
- Use same icons, text, and functionality
- Test both views after changes
- Add synchronization comments
- Follow the synchronization checklist

---

---

## Role-Based Feature Synchronization with Safety and Security

### Core Principle
**CRITICAL RULE**: All features, UI elements, navigation, buttons, and functionality **MUST** be deeply synchronized according to user roles with strict safety and security measures.

### Security-First Synchronization Requirements

#### 1. Role-Based Access Enforcement
**Rule**: Every feature **MUST** be synchronized with role-based access control:

- **Authentication Check**: Always verify `user.is_authenticated` before showing user-specific features
- **Role Verification**: Always check `user.role` before showing role-specific features
- **Context Passing**: All views **MUST** pass `is_admin_page` and `user` context to templates
- **URL Protection**: Role-specific URLs **MUST** be protected by middleware and view decorators
- **Template Conditions**: Use `{% if is_admin_page %}` and `{% if user.role == 'admin' %}` for role-based UI

#### 2. Secure Feature Synchronization
**Rule**: Features **MUST** be synchronized across all pages while maintaining security:

**For Admin Role**:
- Admin-specific features (Control Panel, Admin buttons) **MUST** appear on ALL pages when admin is logged in
- Admin URLs (`/admin/*`) **MUST** be used consistently across all navigation
- Admin logout (`admins:admin_logout`) **MUST** be used instead of regular logout
- Admin styling (yellow avatar, "Super Admin" text) **MUST** be consistent across all pages
- **Security**: Admin features **MUST** be hidden from non-admin users

**For User Role**:
- User-specific features **MUST** appear consistently across all pages
- User URLs (`/user/*`) **MUST** be used for user-specific navigation
- User logout (`users:logout`) **MUST** be used for regular users
- **Security**: User features **MUST** be hidden from unauthenticated users

**For Owner Role**:
- Owner-specific features **MUST** appear consistently across all pages
- Owner URLs (`/owner/*`) **MUST** be used for owner-specific navigation
- **Security**: Owner features **MUST** be hidden from non-owner users

#### 3. Security Measures in Synchronization

**Backend Security**:
- **View Decorators**: Use `@login_required` for authenticated-only views
- **Role Checks**: Verify role in views before processing requests
- **Middleware Protection**: Role-based middleware **MUST** protect role-specific URLs
- **CSRF Protection**: All forms **MUST** include `{% csrf_token %}`
- **Input Validation**: All form inputs **MUST** be validated server-side

**Frontend Security**:
- **Template Conditions**: Use Django template conditions to hide/show features based on role
- **No Client-Side Security**: Never rely on frontend JavaScript for security - always verify on backend
- **Consistent Context**: Always pass `is_admin_page` and `user` context from views to templates
- **URL Consistency**: Use same URL patterns across all pages for same features

#### 4. Synchronization Safety Checklist

When implementing or updating features, **ALWAYS** verify:

- [ ] **Authentication Check**: Feature checks `user.is_authenticated` before display
- [ ] **Role Check**: Feature checks `user.role` before display (if role-specific)
- [ ] **Context Passing**: View passes `is_admin_page` and `user` to template
- [ ] **Backend Protection**: View has appropriate decorators (`@login_required`, role checks)
- [ ] **Middleware Protection**: URL is protected by role-based middleware (if role-specific)
- [ ] **Template Conditions**: Template uses correct conditions (`{% if is_admin_page %}`, `{% if user.role == 'admin' %}`)
- [ ] **URL Consistency**: Same URLs used across all pages for same features
- [ ] **Logout URLs**: Correct logout URL used (`admins:admin_logout` for admin, `users:logout` for users)
- [ ] **CSRF Protection**: All forms include CSRF tokens
- [ ] **Input Validation**: All inputs validated server-side
- [ ] **No Security in JS**: No security checks in JavaScript (only UI hiding/showing)

#### 5. Security Best Practices

**DO**:
- ✅ Always verify authentication and role on backend
- ✅ Use middleware for URL protection
- ✅ Pass role context from views to templates
- ✅ Use template conditions for UI synchronization
- ✅ Keep logout URLs role-specific
- ✅ Validate all inputs server-side
- ✅ Include CSRF tokens in all forms
- ✅ Log security-related events (unauthorized access attempts)

**DON'T**:
- ❌ Never rely on frontend JavaScript for security
- ❌ Never hide sensitive features only with CSS (`display: none`)
- ❌ Never skip backend role verification
- ❌ Never use same logout URL for all roles
- ❌ Never skip CSRF protection
- ❌ Never trust client-side input validation alone
- ❌ Never expose admin features to non-admin users

#### 6. Implementation Example

**Correct Implementation**:
```python
# views.py
@login_required
def my_view(request):
    return render(request, 'template.html', {
        'is_admin_page': request.user.is_authenticated and request.user.role == 'admin',
        'user': request.user,
    })
```

```django
{# template.html #}
{% if user.is_authenticated %}
    {% if is_admin_page %}
        {# Admin-specific features #}
        <a href="/admin/dashboard/">Admin Dashboard</a>
        <form method="post" action="{% url 'admins:admin_logout' %}">
            {% csrf_token %}
            <button>Logout</button>
        </form>
    {% else %}
        {# User-specific features #}
        <a href="/user/dashboard/">User Dashboard</a>
        <form method="post" action="{% url 'users:logout' %}">
            {% csrf_token %}
            <button>Logout</button>
        </form>
    {% endif %}
{% endif %}
```

**Incorrect Implementation**:
```django
{# WRONG: No backend verification #}
<div style="display: none;" id="admin-feature">
    {# This is insecure - can be accessed via browser dev tools #}
</div>

{# WRONG: No role check #}
{% if user.is_authenticated %}
    {# Shows to all authenticated users, not just admins #}
    <a href="/admin/dashboard/">Admin Dashboard</a>
{% endif %}
```

### Security Synchronization Rules Summary

1. **Always verify on backend**: Never trust frontend-only checks
2. **Pass context consistently**: Always pass `is_admin_page` and `user` from views
3. **Use template conditions**: Use Django template conditions for UI synchronization
4. **Protect URLs**: Use middleware and decorators for URL protection
5. **Consistent URLs**: Use same URL patterns across all pages
6. **Role-specific actions**: Use correct logout URLs and action endpoints per role
7. **CSRF protection**: Always include CSRF tokens in forms
8. **Input validation**: Always validate inputs server-side
9. **Log security events**: Log unauthorized access attempts
10. **Test thoroughly**: Test with different roles to ensure security

**This file should be referenced at the start of any new chat session to maintain consistency.**

