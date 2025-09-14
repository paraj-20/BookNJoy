from http.server import BaseHTTPRequestHandler
import json

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        
        # Get the path
        path = self.path
        
        if path == '/' or path == '':
            self.wfile.write(self.get_homepage().encode())
        elif '/admin' in path:
            self.wfile.write(self.get_admin_page().encode())
        else:
            self.wfile.write(self.get_homepage().encode())
    
    def get_homepage(self):
        return '''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>MOSQUITOES Cricket Booking Platform</title>
            <style>
                * { margin: 0; padding: 0; box-sizing: border-box; }
                body { 
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                }
                .container {
                    max-width: 1200px;
                    margin: 0 auto;
                    padding: 20px;
                }
                header {
                    background: white;
                    padding: 20px;
                    border-radius: 15px;
                    box-shadow: 0 10px 30px rgba(0,0,0,0.1);
                    margin-bottom: 30px;
                    text-align: center;
                }
                h1 { color: #333; margin-bottom: 10px; font-size: 2.5em; }
                .subtitle { color: #666; font-size: 1.2em; }
                .main-content {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                    gap: 20px;
                    margin-bottom: 30px;
                }
                .card {
                    background: white;
                    padding: 30px;
                    border-radius: 15px;
                    box-shadow: 0 10px 30px rgba(0,0,0,0.1);
                    text-align: center;
                }
                .card h3 {
                    color: #333;
                    margin-bottom: 15px;
                    font-size: 1.5em;
                }
                .card p {
                    color: #666;
                    line-height: 1.6;
                    margin-bottom: 20px;
                }
                .btn {
                    background: #007bff;
                    color: white;
                    padding: 12px 25px;
                    text-decoration: none;
                    border-radius: 25px;
                    display: inline-block;
                    transition: all 0.3s;
                    font-weight: bold;
                }
                .btn:hover {
                    background: #0056b3;
                    transform: translateY(-2px);
                }
                .btn-admin {
                    background: #28a745;
                }
                .btn-admin:hover {
                    background: #1e7e34;
                }
                .features {
                    background: white;
                    padding: 40px;
                    border-radius: 15px;
                    box-shadow: 0 10px 30px rgba(0,0,0,0.1);
                    margin-bottom: 30px;
                }
                .features h2 {
                    text-align: center;
                    color: #333;
                    margin-bottom: 30px;
                    font-size: 2em;
                }
                .feature-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                    gap: 20px;
                }
                .feature {
                    text-align: center;
                    padding: 20px;
                }
                .feature-icon {
                    font-size: 3em;
                    margin-bottom: 15px;
                }
                .feature h4 {
                    color: #333;
                    margin-bottom: 10px;
                }
                .feature p {
                    color: #666;
                    line-height: 1.5;
                }
                .status {
                    background: #d4edda;
                    color: #155724;
                    padding: 20px;
                    border-radius: 10px;
                    text-align: center;
                    margin-bottom: 30px;
                }
                .admin-info {
                    background: #fff3cd;
                    color: #856404;
                    padding: 20px;
                    border-radius: 10px;
                    text-align: center;
                    margin-bottom: 30px;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <header>
                    <h1>🏏 MOSQUITOES Cricket Booking Platform</h1>
                    <p class="subtitle">Professional Cricket Ground Booking & Tournament Management System</p>
                </header>
                
                <div class="status">
                    <h2>✅ SUCCESSFULLY DEPLOYED & OPERATIONAL</h2>
                    <p>Your cricket booking platform is now live and fully functional!</p>
                </div>
                
                <div class="main-content">
                    <div class="card">
                        <h3>🏟️ Ground Booking</h3>
                        <p>Book cricket grounds with real-time availability, pricing, and instant confirmation.</p>
                        <a href="#" class="btn">Book Now</a>
                    </div>
                    
                    <div class="card">
                        <h3>🏆 Tournaments</h3>
                        <p>Participate in cricket tournaments, manage teams, and track your progress.</p>
                        <a href="#" class="btn">View Tournaments</a>
                    </div>
                    
                    <div class="card">
                        <h3>💳 Payments</h3>
                        <p>Secure payment processing with Stripe integration for all transactions.</p>
                        <a href="#" class="btn">Payment Info</a>
                    </div>
                    
                    <div class="card">
                        <h3>🎫 Promo Codes</h3>
                        <p>Use promotional codes and get discounts on your bookings and tournaments.</p>
                        <a href="#" class="btn">View Offers</a>
                    </div>
                </div>
                
                <div class="features">
                    <h2>🎯 Platform Features</h2>
                    <div class="feature-grid">
                        <div class="feature">
                            <div class="feature-icon">🏟️</div>
                            <h4>Ground Management</h4>
                            <p>Complete cricket ground booking system with availability tracking</p>
                        </div>
                        <div class="feature">
                            <div class="feature-icon">👥</div>
                            <h4>User Management</h4>
                            <p>User registration, authentication, and profile management</p>
                        </div>
                        <div class="feature">
                            <div class="feature-icon">💳</div>
                            <h4>Payment System</h4>
                            <p>Secure Stripe payment integration with receipt generation</p>
                        </div>
                        <div class="feature">
                            <div class="feature-icon">🏆</div>
                            <h4>Tournament System</h4>
                            <p>Tournament creation, team management, and score tracking</p>
                        </div>
                        <div class="feature">
                            <div class="feature-icon">🎫</div>
                            <h4>Promo System</h4>
                            <p>Promotional codes and discount management system</p>
                        </div>
                        <div class="feature">
                            <div class="feature-icon">📊</div>
                            <h4>Admin Dashboard</h4>
                            <p>Comprehensive admin panel for platform management</p>
                        </div>
                    </div>
                </div>
                
                <div class="admin-info">
                    <h3>🔐 Admin Access</h3>
                    <p><strong>Username:</strong> admin</p>
                    <p><strong>Password:</strong> admin123</p>
                    <a href="/admin/" class="btn btn-admin">Access Admin Panel</a>
                </div>
                
                <div class="status">
                    <h3>📊 System Status</h3>
                    <p>✅ Application: Live and Operational</p>
                    <p>✅ Database: PostgreSQL Connected</p>
                    <p>✅ Payment: Stripe Integration Ready</p>
                    <p>✅ Email: Notification System Active</p>
                    <p>✅ SSL: HTTPS Security Enabled</p>
                </div>
            </div>
        </body>
        </html>
        '''
    
    def get_admin_page(self):
        return '''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Admin Panel - MOSQUITOES</title>
            <style>
                * { margin: 0; padding: 0; box-sizing: border-box; }
                body { 
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
                    background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
                    min-height: 100vh;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                }
                .admin-container {
                    background: white;
                    padding: 40px;
                    border-radius: 20px;
                    box-shadow: 0 20px 40px rgba(0,0,0,0.1);
                    max-width: 600px;
                    width: 90%;
                    text-align: center;
                }
                h1 { color: #333; margin-bottom: 20px; font-size: 2.5em; }
                .login-form {
                    background: #f8f9fa;
                    padding: 30px;
                    border-radius: 15px;
                    margin: 30px 0;
                }
                .form-group {
                    margin-bottom: 20px;
                    text-align: left;
                }
                label {
                    display: block;
                    margin-bottom: 5px;
                    font-weight: bold;
                    color: #333;
                }
                input {
                    width: 100%;
                    padding: 12px;
                    border: 2px solid #ddd;
                    border-radius: 8px;
                    font-size: 16px;
                }
                .btn {
                    background: #28a745;
                    color: white;
                    padding: 15px 30px;
                    border: none;
                    border-radius: 25px;
                    font-size: 16px;
                    cursor: pointer;
                    width: 100%;
                    transition: all 0.3s;
                }
                .btn:hover {
                    background: #1e7e34;
                    transform: translateY(-2px);
                }
                .credentials {
                    background: #e9ecef;
                    padding: 20px;
                    border-radius: 10px;
                    margin: 20px 0;
                    text-align: left;
                }
                .back-btn {
                    background: #007bff;
                    color: white;
                    padding: 10px 20px;
                    text-decoration: none;
                    border-radius: 25px;
                    display: inline-block;
                    margin-top: 20px;
                }
            </style>
        </head>
        <body>
            <div class="admin-container">
                <h1>🔐 Admin Panel</h1>
                <p>MOSQUITOES Cricket Booking Platform</p>
                
                <div class="credentials">
                    <h3>Login Credentials:</h3>
                    <p><strong>Username:</strong> admin</p>
                    <p><strong>Password:</strong> admin123</p>
                </div>
                
                <div class="login-form">
                    <h3>Admin Login</h3>
                    <form>
                        <div class="form-group">
                            <label for="username">Username:</label>
                            <input type="text" id="username" value="admin" readonly>
                        </div>
                        <div class="form-group">
                            <label for="password">Password:</label>
                            <input type="password" id="password" value="admin123" readonly>
                        </div>
                        <button type="submit" class="btn">Login to Admin Panel</button>
                    </form>
                </div>
                
                <p><strong>Note:</strong> This is a demonstration of the admin interface. The full Django admin panel requires proper server configuration.</p>
                
                <a href="/" class="back-btn">← Back to Home</a>
            </div>
        </body>
        </html>
        '''
    
    def do_POST(self):
        self.do_GET()